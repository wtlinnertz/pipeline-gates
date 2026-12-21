# chore(onboard): specify current gate behaviour and tie tests to requirement IDs

## Why

pipeline-gates holds the gate code every pipeline project calls, and nothing in its own repo states what
that code must do. Without requirements the repo cannot run its own lint and traceability gates, so a
change that loosens a gate has no spec to disagree with (roadmap item 2, Change 2).

## What Changes

- EARS requirements for what the code does today, numbered from REQ-500 and REQ-SEC-500.
- The existing tests renamed to carry the IDs they prove (mapping in `design.md`; not applied yet).
- New tests for requirements no existing test proves, then the edits that let the gates run here.
- No gate behaviour changes. Bugs found while writing the specs are listed in `findings.md` and are not
  specified.

## Capabilities

### New Capabilities

- `requirement-parsing`: spec file discovery, the two layouts and the ID format.
- `gate-lint`: EARS and ID checks.
- `gate-test`: running the project's test command.
- `gate-rtm`: traceability from test results and commits.
- `gate-mermaid`: design diagrams render.
- `gates-config`: the per-project configuration file.
- `cli`: the command line, gate order and error reporting.
- `composite-action`: the GitHub action that runs a gate.

### Modified Capabilities

None. The repo has no specs yet.

## Impact

`openspec/` now. Later in this change: `tests/test_gates.py`, `pyproject.toml`, `tools/gates.toml`,
`.github/` and `README.md`. `src/` and `action.yml` are not changed.

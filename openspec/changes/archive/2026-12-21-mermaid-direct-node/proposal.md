# fix(mermaid): start Node directly, without a command shell

## Why

The mermaid gate should start its renderer the same way on every platform: Node runs the mermaid-cli that
the repo installed, with no command shell in between, so a document's file name is only ever data
(roadmap item 160).

## What Changes

- The gate runs `node <mermaid-cli script> -i <document> ...`. It finds the script from the `bin` entry of
  the repo's own `node_modules/@mermaid-js/mermaid-cli/package.json`.
- **BREAKING** for a project that relies on a global mermaid-cli or one in npx's cache: only the repo's own
  `node_modules` is used now. Such a project adds mermaid-cli to its `package.json` and runs `npm ci`.
- Node missing and mermaid-cli missing are reported separately, each with how to fix it.
- The gate still never downloads anything.

Not in this change: how programs are looked up on PATH (item 161), stale test results (item 162),
items 163 to 166, a version bump and a release.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gate-mermaid`: adds REQ-SEC-506 (no command shell). Rewords and renames REQ-536 to cover both Node and
  mermaid-cli missing. REQ-SEC-501 (no download) is unchanged and stays true.

## Impact

- Code: `src/pipeline_gates/mermaid.py` (`check`).
- Tests: the `Mermaid` class in `tests/test_gates.py`.
- Docs: `README.md` line 23.
- Dependencies: none added. The gates stay on the Python standard library.
- `action.yml`, the workflows and `tools/gates.toml` are not changed.

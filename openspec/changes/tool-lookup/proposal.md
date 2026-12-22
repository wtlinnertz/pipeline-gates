# feat(gates): run git and Node from a PATH folder outside the repo

## Why

`rtm` runs git and `mermaid` runs Node. The gates find both by one rule and start them by absolute path
(roadmap item 161).

## What Changes

- One small helper finds a program by name. It reads PATH itself and returns an absolute path in a folder
  outside the repo, or nothing.
- `rtm` uses it for git and `mermaid` uses it for Node.
- If git is not found, `rtm` fails and says how to fix it. The Node message now also says where the gate
  looks.
- **BREAKING** for a project whose only git or Node is installed inside the repo, such as in `.venv`: that
  copy is skipped. Install the program outside the repo.
- On Windows only `git.exe` and `node.exe` count.
- `mermaid` starts its renderer with `NoDefaultCurrentDirectoryInExePath` set, so that on Windows a program
  the renderer starts by name is not taken from the current folder.

Not in this change: the test command in `tools/gates.toml`, which runs the project's own code by design;
items 162 to 166 and 172 to 174; a version bump; a release.

## Capabilities

### New Capabilities

- `program-lookup`: how the gates find the outside programs they run. Adds REQ-SEC-507.

### Modified Capabilities

- `gate-rtm`: adds REQ-555 (git is missing).
- `gate-mermaid`: adds REQ-SEC-508 (programs the renderer starts). The Source lines of REQ-536 and
  REQ-SEC-506 change; what they require is unchanged.

## Impact

- Code: a new `src/pipeline_gates/programs.py`; `mermaid.py` (`check`, and `find_node` goes away);
  `rtm.py` (`read_git_log`).
- Tests: `tests/test_gates.py`.
- Docs: the Dependencies item in `README.md`.
- Dependencies: none added. The gates stay on the Python standard library.
- No file that `.github/CODEOWNERS` lists is changed, nor `action.yml`.

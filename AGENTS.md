# Agent rules

For every agent and every tool that works in this repository. People follow the same rules.

## Commands

- Install: `python -m pip install ".[test]"` (pytest, for the tests). The mermaid gate also needs Node.js and
  mermaid-cli, but only once a file in `docs/designs/` has a diagram. This repo has none, so nothing to install.
- Build: none yet. Write the project's build command here in Phase 5.
- Tests: `python -P -m pipeline_gates test` (runs `[tests] command` in `tools/gates.toml`)
- Every gate a pull request runs, except the security scans: `python -P -m pipeline_gates all --require-commits`

Run the last one before you open a pull request, with your work committed.

Run the gates with Python, never a `pipeline-gates` or `uvx` launcher: Windows Smart App Control blocks
the launchers uv generates. This project has no `central/` folder, so `PYTHONPATH` points at the kit
checkout's `central/pipeline-gates/src`, the pinned release, for one call only. In PowerShell, with
`<kit>` the kit checkout's folder:

```powershell
$saved = $env:PYTHONPATH; $env:PYTHONPATH = '<kit>\central\pipeline-gates\src'
try { python -P -m pipeline_gates all --require-commits } finally { $env:PYTHONPATH = $saved }
```

Roadmap item 139 will let the kit's scripts do this for any repo.

## Phase order

Finish one phase before the next, and start a fresh session for each.

1. **Constitution**: the project's principles, in `.specify/memory/constitution.md`.
2. **Design**: the design doc and its diagrams, in `docs/designs/`.
3. **Brief**: the leadership brief, in `docs/briefs/`. Leadership approves it before any spec.
4. **Spec**: requirements in EARS form, each with an ID of the form `REQ-001` or `REQ-SEC-001`.
5. **Build**: test first. Show each new test fail before you make it pass, and name it for its ID.
6. **Close-out**: design and code agree, the traceability matrix is complete, v1 is tagged.
7. **Changes after v1**: each starts as an OpenSpec change, in `openspec/changes/`.

Spec and code for the same requirement go in one pull request (Phases 4 and 5 together).

## Refs: line

Name the requirements a commit implements in one line of its message, with full IDs, never wrapped:
`Refs: REQ-001, REQ-SEC-002`. Attribution lines go below it, never in its place.

- On a pull request, CI fails when a requirement has no commit with its ID. It reads the commits on the
  branch, not the description.
- End the pull request description with the same line. The squash merge copies it to `main`.

## Pushing a finished change

For the owner's Claude sessions. The owner approved this in advance on 2026-12-27. Once an OpenSpec change is
reviewed by a fresh agent that didn't write it, fixed and archived, push its branch and open its pull request
without asking again, unless told to stop first. Use the kit's
`setup/Complete-Phase.ps1 -Change <name> -Path <this repo>`, which does both with Claude's own GitHub login.
Never type `git push` for such a change. If the script refuses, stop and show the owner what it printed.

This doesn't cover a change to a file that `.github/CODEOWNERS` lists on a line other than `*`. Check that and
the review yourself first, because the script doesn't check either one in full. It covers no merge, tag or
release either. Those stay with the owner.

## Ask before deciding

Stop and ask the owner, with a recommendation and what the other choice costs, before you:

- change what was asked for: its scope, a requirement, or behaviour someone relies on
- change a file that `.github/CODEOWNERS` lists on a line other than `*`, such as the gates or these rules
- add a dependency or an MCP server: pin its exact version, and give it only the access it needs
- delete or overwrite anything git cannot bring back
- merge, tag, release or deploy

`.mcp.json` has no servers on purpose. Anything smaller: take the sensible option and say so in the
pull request.

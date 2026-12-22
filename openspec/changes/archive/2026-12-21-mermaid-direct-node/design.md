# Design

## Context

See `proposal.md` for why. `check` in `src/pipeline_gates/mermaid.py` builds one command per document and
runs it with `subprocess.run` and an argument list. The gate works from the current folder, the repo root,
as it already does for `tools/gates.toml` and the browser settings files.

mermaid-cli 12.2.0 has `"bin": {"mmdc": "src/cli.js"}`, a plain script that Node runs directly. It needs
Node.js 22.13 or later.

## Goals / Non-Goals

**Goals:** one way to start the renderer on every platform; a clear message for each missing piece.

**Non-Goals:** changing which documents are checked, the browser settings, or how errors are shortened.
How `node`, `npx` and `git` are looked up on PATH is item 161.

## Decisions

- **Start Node with the script as an argument.** The command is `[node, <script>, "-i", <document>, "-o",
  <output>]`, plus `-p <settings>` as today. There is no npx, launcher file or `shell=True`: Node can run
  the script itself, so nothing else is needed.
- **Read the script's path from the package's `bin.mmdc` entry**, relative to the package folder, not a
  hard-coded `src/cli.js`. The path is the package's to change, and `bin` is where it publishes it.
- **Only the repo's own `node_modules` is used.** The gate looks in
  `node_modules/@mermaid-js/mermaid-cli/` under the repo root and nowhere else. A global mermaid-cli, or
  one in npx's cache, which npx could find, no longer counts. The version that renders is then the one the
  project pinned, and nothing can be downloaded (REQ-SEC-501). Looking in the global folder too was
  rejected: it needs npm to find it, and it lets two machines render with different versions.
- **On Windows, ask for `node.exe`; elsewhere, `node`.** `shutil.which("node")` on Windows can return a
  `node.cmd`, which is not Node itself. Asking for the program by its full name skips it. The lookup can
  still return a longer name such as `node.exe.cmd`, so a result that does not end in `.exe`, in any letter
  case, also counts as Node not found. This sets which kind of file is accepted, not where the gate looks,
  which stays with item 161.
- **Two messages.** Node is checked first.
  - Node: `Node.js not found. Install Node.js 22 (22.13 or later), then run 'npm ci'.`
  - mermaid-cli: `mermaid-cli is not installed in this repo's node_modules. Run 'npm ci'. If package.json
    does not list @mermaid-js/mermaid-cli, add it first.`
- **A damaged install counts as not installed.** Unless `package.json` can be read and its `bin.mmdc` is a
  string that names an existing file (`is_file()`, so not a folder), the second message is shown. `npm ci`
  fixes a damaged install. Past that check the gate trusts the renderer's exit code, as before.

## Risks / Trade-offs

- [A project with only a global mermaid-cli starts to fail] → The message says what to add and run.
- [A package manager without a `node_modules` folder, such as Yarn Plug'n'Play, is not supported] → The
  same message. The projects this gate serves use npm.
- [A later mermaid-cli renames its `mmdc` entry] → The gate fails with the second message, which `npm ci`
  does not fix; the gate needs a change then.
- [A Windows Node manager offers only a `.cmd` or `.bat` launcher] → The gate reports Node.js as not found
  although `node` works in a terminal. Installing Node.js itself fixes it.
- [CI runs the tests on Linux only] → The Windows-only tests run on the owner's laptop, not in CI.
- [Unit tests never start a browser] → `tasks.md` has one real check with mermaid-cli 12.2.0.

## Migration Plan

Callers pin a commit SHA, so nothing changes for them until they take a release that includes this. To roll
back, a caller pins the earlier SHA again.

# Tasks

## 1. Start the renderer directly

- [x] 1.1 Change the `Mermaid.render` test helper: fake the Node lookup, and write a small `node_modules/@mermaid-js/mermaid-cli/` (a `package.json` with `bin.mmdc`, and the script it names) that a test can leave out. Update `test_REQ_SEC_501_...` to compare the whole command with `[node, <script>, "-i", <document>, "-o", <output>]` and to expect one call only. Verify that test fails before 1.4 and passes after it.
- [x] 1.2 Add REQ-SEC-506 tests, named for the ID. (a) The gate's real `subprocess.run` starts `sys.executable` in place of Node (on Windows it ends in `.exe`), with a Python file as the package's script that records its arguments. For file names with shell characters that are valid on Windows and Linux (`&`, `;`, `%`, `^`, `$`, `'`, parentheses, spaces, and names with no spaces), each name arrives exactly, as one argument. (b) Windows only, with a valid mermaid-cli package present: when PATH has only a `node.cmd`, a `node.bat` or a `node.exe.cmd`, the real lookup leads to a message that starts with `Node.js not found`, and nothing is started. Verify both fail before 1.4 and pass after it.
- [x] 1.3 Replace the REQ-536 test with tests for: Node missing; mermaid-cli missing; and a damaged install (unreadable `package.json`, JSON that is not an object, `bin` as a string, no `bin.mmdc`, an empty `bin.mmdc`, script file absent). Each checks exit 1, that nothing was started, and `npm ci` in the message. Node missing expects `Node.js not found` and not `mermaid-cli is not installed`; the others expect the reverse. Verify they fail before 1.4 and pass after it.
- [x] 1.4 Change `check` in `src/pipeline_gates/mermaid.py` as `design.md` decides, standard library only. Verify the whole suite passes and `git grep -n npx -- src tests` finds nothing.
- [x] 1.5 Change `README.md` line 23 to say that `mermaid` runs Node with the mermaid-cli in the project's own `node_modules`. Verify `git grep -n npx -- README.md` finds nothing.

## 2. Real check on the owner's Windows laptop

Use a throwaway folder outside this repo, with `npm install --save-exact @mermaid-js/mermaid-cli@12.2.0`, an
empty `tools/gates.toml` and a `docs/designs/` folder. Run the gate there with
`python -P -m pipeline_gates mermaid` and `PYTHONPATH` on this repo's `src`. Nothing from this group is
committed.

- [x] 2.1 Add one valid diagram in a file whose name holds shell characters; the owner supplies the name. Run the gate. Verify it prints `mermaid: OK`, exits 0 and leaves no new file or folder.
- [x] 2.2 Show that the diagram renders: from a short Python script, run the gate's command as an argument list, with `-o` in a folder that is kept. Verify an SVG of the diagram is there.
- [x] 2.3 Add a second file with a broken diagram and run this branch's code. Verify the gate exits 1 and reports that file with its Mermaid parse error, and does not report the first file.
- [x] 2.4 Give the owner the output of 2.1 to 2.3, then delete the throwaway folder. Verify `git status` shows nothing from this group.

## 3. All gates

- [ ] 3.1 Run `python -P -m pipeline_gates lint --roots openspec/changes/mermaid-direct-node/specs`, then `python -P -m pipeline_gates all --require-commits` as `AGENTS.md` says, with the work committed. Verify both exit 0.

## Workflow follow-up

- Commits that carry this work have one line `Refs: REQ-536, REQ-SEC-506`.
- The normal gates read `openspec/specs`, so they check REQ-SEC-506 only once this change is archived. Run
  `all --require-commits` again after archiving.

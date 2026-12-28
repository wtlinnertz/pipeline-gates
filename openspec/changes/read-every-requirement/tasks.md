# Tasks

Tests are in `tests/test_gates.py`, in temporary folders with synthetic data, through the command line. Each refusal test is
shown failing first, for the reason its rule names. A test that passes from the start is shown to fail once with the code
broken on purpose.

## 1. Code blocks and the byte order mark (REQ-500, REQ-501, REQ-502, REQ-592, REQ-593)

- [x] 1.1 Add tests: a requirement in a block of backticks or tildes, indented, in a list item or without a closing fence is not read. A shorter or other fence doesn't close a block. Code on one line starts none. A malformed ID in a block is still reported. A block ends a statement in both layouts, and the paragraph after a block under a heading is the statement. Verify each fails before 1.3, or fails with the code broken on purpose.
- [x] 1.2 Add a test that a file with a byte order mark gives the same `lint` and `rtm` result as without it, in both layouts. Verify it fails before 1.3.
- [x] 1.3 Read the file without the mark and blank its code blocks in `reqs.py`. Verify the tests of 1.1 and 1.2 pass.

## 2. IDs and headings that were not read (REQ-590, REQ-591, REQ-523)

- [x] 2.1 Add refusal tests for REQ-590: every layout that REQ-590 names and more, each place listed once, a file with nothing else in it, an ID in a code block, and a loop that combines bullets, wrappers and separators and accepts only "read" or "reported". Verify each fails before 2.4.
- [x] 2.2 Add tests for what is accepted: a malformed word is reported once, an ID in a longer word is none, a reference in another form to a defined ID, an ID that only the configured roots define, a configured root that doesn't exist. Verify each fails with the code broken on purpose.
- [x] 2.3 Add tests for REQ-591: a heading without an ID, in another letter case, of level one, indented or in bold is reported, and one in a code block isn't. Verify the refusals fail before 2.4 and the last one with the code broken on purpose.
- [x] 2.4 Find the named IDs and the headings in `reqs.py`, compare them in `lint.py` and call that from `run_lint` before `load`. Verify the tests of 2.1 to 2.3 pass, and `lint --roots openspec/changes/read-every-requirement/specs` passes on this change.
- [x] 2.5 Update the "Specs" bullet in `README.md` and the text at the top of `reqs.py`. Verify by reading both against the spec deltas.

## 3. Statements nobody filled in (REQ-510, REQ-594)

- [x] 3.1 Add refusal tests: a placeholder, `TBD`, `TBC`, `TODO` or punctuation as the system or the response, a placeholder as each kind of clause, and an open point in capitals inside the text. Verify each fails before 3.3.
- [x] 3.2 Add tests for what is accepted: placeholders beside other text, a link as the response, the TODO list, the words in a code span and in lowercase inside a sentence. Verify each fails with the code broken on purpose.
- [x] 3.3 Name the system and the response in `EARS` and check them in `lint`. Verify the tests of 3.1 and 3.2 and the older EARS tests pass.

## 4. All gates

- [x] 4.1 Run the whole suite on Windows. Verify nothing fails.
- [x] 4.2 With the work committed, run `all --require-commits` as `AGENTS.md` says with the pinned release, and with this branch's `src` on this change's specs (`--roots`). Verify both exit 0.

## Workflow follow-up

- Until the archive step puts the new scenarios of REQ-523 in the main specs, this branch's `lint` reports the two example IDs there. After it, run `all --require-commits --base origin/main` with this branch's `src`.

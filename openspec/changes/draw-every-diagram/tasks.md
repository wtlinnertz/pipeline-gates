# Tasks

Tests are in `tests/test_gates.py`, in temporary folders with synthetic data, through the command line. The fake renderer uses
mermaid-cli's own expression to decide what it draws. Each refusal test is shown failing first, for the reason its rule
names. A test that passes from the start is shown to fail once with the code broken on purpose.

## 1. Every diagram is drawn (REQ-600)

- [ ] 1.1 Add a fake renderer that writes the SVG files the real one writes. Move the tests that fake the renderer without an SVG to it, and list each changed test in section 4. Verify they still pass on the old code, apart from what section 4 names.
- [ ] 1.2 Add refusal tests: each form of a block in the list of the proposal, a mixed opening beside a quoted block, one good block beside one in a quote with both line numbers, a block swallowed by an unclosed one, two documents where one's diagrams can't count for the other. Verify each fails before 1.4 because the gate exits 0.
- [ ] 1.3 Add tests for what stays accepted: one block, two blocks, an indented block, colons, blanks after a fence, a byte order mark, CRLF line ends, a line that starts with the word after a closing fence. Also that a document the renderer refuses is reported once, without the numbers. Verify each fails with the code broken on purpose.
- [ ] 1.4 Count the blocks and compare them with the SVG files, with a temporary folder for each document. Verify the tests of 1.1 to 1.3 pass.

## 2. Which files are checked (REQ-532, REQ-SEC-506)

- [ ] 2.1 Add tests for all five endings, in lowercase and capitals, both drawn and refused, and for a file name with shell characters on a copied document. Verify they fail before 2.2.
- [ ] 2.2 Find the files by their ending in any letter case, copy a document whose Markdown ending the renderer doesn't know, and give a whole diagram an `.svg` output. Verify the tests of 2.1 pass.

## 3. Nothing to draw (REQ-533)

- [ ] 3.1 Add tests: no folder, an empty folder, a code span that names the opening, the bare word. Each prints SKIPPED with the folders, needs no Node and exits 0. A pass prints the number of diagrams drawn. Verify they fail before 3.2.
- [ ] 3.2 Print SKIPPED or the number in `run_mermaid`. Update `README.md` and the text at the top of `mermaid.py` and `cli.py`. Verify the tests of 3.1 pass, and read the text against the spec delta.

## 4. All gates

- [ ] 4.1 List every existing test that changed, with what it still checks. Verify against the diff that none lost a check.
- [ ] 4.2 Run the whole suite on Windows. Verify nothing fails.
- [ ] 4.3 With the work committed, run `all --require-commits`, once with `PYTHONPATH` on this branch's `src` and `--base origin/main`, once on the pinned release. Verify both exit 0.

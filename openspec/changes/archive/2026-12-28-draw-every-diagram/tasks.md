# Tasks

Tests are in `tests/test_gates.py`, in temporary folders with synthetic data, through the command line. The fake renderer uses
mermaid-cli's own expression to decide what it draws. Each refusal test is shown failing first, for the reason its rule
names. A test that passes from the start is shown to fail once with the code broken on purpose.

## 1. Every diagram is drawn (REQ-600)

- [x] 1.1 Add a fake renderer that writes the SVG files the real one writes. Move the tests that fake the renderer without an SVG to it, and list each changed test in section 4. Verify they still pass on the old code, apart from what section 4 names.
- [x] 1.2 Add refusal tests: each form of a block in the list of the proposal, a mixed opening beside a quoted block, one good block beside one in a quote with both line numbers, a block swallowed by an unclosed one, two documents where one's diagrams can't count for the other. Verify each fails before 1.4 because the gate exits 0.
- [x] 1.3 Add tests for what stays accepted: one block, two blocks, an indented block, colons, blanks after a fence, a byte order mark, CRLF line ends, a line that starts with the word after a closing fence. Also that more SVG files than blocks fail, and that a document the renderer refuses is reported once, without the numbers. Verify each fails with the code broken on purpose.
- [x] 1.4 Count the blocks and compare them with the SVG files, with a temporary folder for each document. Verify the tests of 1.1 to 1.3 pass.

## 2. Which files are checked (REQ-532, REQ-SEC-506)

- [x] 2.1 Add tests for all five endings, in lowercase and capitals, both drawn and refused, for a file that isn't UTF-8, and for a file name with shell characters on a copied document. Verify they fail before 2.2.
- [x] 2.2 Find the files by their ending in any letter case, copy a document whose Markdown ending the renderer doesn't know, and give a whole diagram an `.svg` output. Verify the tests of 2.1 pass.

## 3. Nothing to draw (REQ-533)

- [x] 3.1 Add tests: no folder, an empty folder, a code span that names the opening, the bare word. Each prints SKIPPED with the folders, needs no Node and exits 0. A pass prints the number of diagrams drawn. Verify they fail before 3.2.
- [x] 3.2 Print SKIPPED or the number in `run_mermaid`. Update `README.md` and the text at the top of `mermaid.py` and `cli.py`. Verify the tests of 3.1 pass, and read the text against the spec delta.

## 4. All gates

- [x] 4.1 List every existing test that changed, with what it still checks. Verify against the diff that none lost a check.
- [x] 4.2 Run the whole suite on Windows. Verify nothing fails.
- [x] 4.3 With the work committed, run `all --require-commits`, once with `PYTHONPATH` on this branch's `src` and `--base origin/main`, once on the pinned release. Verify both exit 0.

Existing tests that changed. The fake renderer now writes the SVG files that the real one writes:

- `test_REQ_533_no_design_docs_passes`, now `..._is_skipped`: runs the command line in place of `check` and expects SKIPPED.
- `test_REQ_533_no_design_folder_prints_ok_without_node`, now `..._is_skipped_without_node`: SKIPPED in place of OK, still exit 0 and no Node.
- `test_REQ_533_REQ_565_only_docs_designs_may_be_missing`: SKIPPED in place of OK. The refusals are the same.
- `test_REQ_SEC_501_renderer_is_run_without_installing_it`: the output is named `out.md`, no longer numbered. The whole command is still compared.
- `test_REQ_SEC_506_file_names_reach_the_renderer_as_one_argument`: the recorder draws an SVG. A copied document is new. Every name is still compared.
- `test_REQ_SEC_506_a_command_file_is_not_accepted_as_node`, `test_REQ_SEC_507_mermaid_starts_the_node_outside_the_repo` and both
  `test_REQ_SEC_508_...` tests: only the fake changed.
- The tests of REQ-534, REQ-536, REQ-537 and REQ-SEC-502 use the changed helper `render`. Their own text is the same.

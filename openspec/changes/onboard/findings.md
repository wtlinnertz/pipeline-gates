# Findings

Bugs and weak tests found while writing the specs. None is specified and none is fixed in this change.
Each needs a roadmap item. Reproduced on Windows with Python 3.12, except B12, B13 and B14, which
come from reading the code.

Security findings are tracked privately by the owner and fixed in their own pull requests.

## Gates that pass, crash or hang when they should not

| # | Bug | Effect |
| --- | --- | --- |
| B5 | Requirement lines with no list marker and no blank line between them are joined | The second is never linted or traced |
| B6 | An ID written with underscores in a spec is neither a requirement nor malformed | The requirement is silently not linted or traced |
| B7 | A requirement heading with no ID, or a lowercase ID, is ignored | Same effect as B6 |
| B8 | A line that looks like a list requirement inside a code fence is read as one | A false requirement or a false duplicate |
| B9 | A test case marked both skipped and failed or errored counts as skipped | Another passing test can then mark the requirement OK |
| B10 | The EARS pattern backtracks exponentially on repeated clauses with no valid ending | 22 clauses took 0.7 s, and each further 4 about 16 times longer, so one line can hang lint |
| B11 | `load_config` does not check types | A string `design_dirs` is read as characters: it can skip a broken diagram and print OK, or, with a slash, search the whole drive. A string `roots` gives a misleading error. A number or a non-table section ends in a stack trace |
| B12 | `read_git_log` decodes with the Windows code page (reproduced), as does `mermaid` for renderer output (read) | A commit message with some non-ASCII characters crashes `rtm` with a stack trace |
| B13 | `render` does not escape test names | A name holding a pipe or a newline breaks the matrix table |
| B14 | `run_rtm` does not create the folder of `--out` | A path in a missing folder fails the gate |

## Trust limit

`tools/gates.toml` comes from the pull request's checkout, so a PR that empties `[specs] roots` makes
`lint` and `rtm` print SKIPPED and pass. The control is review of that file: `CODEOWNERS` lists it, but
blocks a merge only if branch protection requires a code owner's review.

## Tests

| # | Test (old name) | Why its logic would have to change |
| --- | --- | --- |
| T1 | `test_valid_speckit_spec_passes`, `test_commas_inside_a_precondition_are_valid_ears` | Both assert only that lint returns no error, which is also true if the parser reads nothing. They should assert the number of requirements read |
| T2 | `test_comment_in_a_test_file_no_longer_counts` | Nothing under test is given the comment file, so it cannot prove that file text is ignored. It is named for REQ-525 only |
| T3 | `test_js_style_names_and_class_names_count` | No case holds an ID in a class name |

Limit, not a bug: only backtick fences mark a diagram file, so a tilde-fenced mermaid block is not
checked.

## Found in tasks 1 and 2

- Low `src/pipeline_gates/cli.py:29`: `_say` does not flush, so when output is piped, as in CI, the test command's output comes before the `test: running:` line.
- Low `tests/test_gates.py:72`: every test leaves its temp folder behind; `setUp` makes one and nothing removes it.

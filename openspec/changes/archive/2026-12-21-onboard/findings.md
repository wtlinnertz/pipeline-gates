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

## Found in the branch review

- Low `src/pipeline_gates/rtm.py:49`: only XML parse errors are caught, so a result file with an unknown encoding ends in a stack trace, and one with an unsupported encoding fails without naming the file. REQ-522 is not true for these.
- Low `src/pipeline_gates/reqs.py:33`: `REQ-001-foo` defines REQ-001 as well as being reported as malformed. Lint still fails, but REQ-503 is not strictly true.
- Low `src/pipeline_gates/rtm.py:112`: REQ-528 should say "with passing tests and none failing". With one of each, the status is FAILING TEST, as REQ-524 says.
- Low `tests/test_gates.py:98`: no test covers a dash after the ID or a list marker other than `-` (REQ-500), or a heading that ends a wrapped statement (REQ-501).
- Low `tests/test_gates.py:93`: only level 3 headings are tested, not two to six (REQ-502).
- Low `tests/test_gates.py:128`: a four-digit ID is tested in a list item, not in a heading (REQ-503).
- Low `tests/test_gates.py:421`: no test has a spec that holds only malformed IDs (REQ-513).
- Low `tests/test_gates.py:245`: no test has a document two folders deep or a second design folder (REQ-532).
- Low `tests/test_gates.py:252`: the 8-line and 800-character limits, and the gate's use of the summary, are not tested (REQ-535).
- Low `tests/test_gates.py:568`: a missing gate argument is not tested (REQ-543).
- Low `tests/test_gates.py:350`: `--roots` is tested with lint only, and not against configured roots it should replace (REQ-545).
- Low `tests/test_gates.py:606`: the stream of rtm's failure lines and of the empty-command error is not tested (REQ-548).
- Low `openspec/changes/onboard/proposal.md:12`, `openspec/changes/onboard/design.md:14`: written before the renames and new tests, so "not applied yet", "Proposed only" and "in this round" are out of date. The partly proven table also misses clauses of REQ-510, REQ-524, REQ-526 and REQ-528, which now have tests.
- Low `AGENTS.md:7`: the Install line also installs a copy of this repo's gates, so a gates command run without the `PYTHONPATH` lines uses that copy, not the pinned release.

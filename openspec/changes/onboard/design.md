# Design

## Context

See `proposal.md` for why. The process is Phase 0c of the kit's runbook, decided in the kit's
`docs/designs/onboard-existing-repo.md`. This file records steps 5 and 6: where the code and
`README.md` disagree, and the proposed test names.

## Goals / Non-Goals

**Goals:** requirements that state today's behaviour; one approved name per existing test.

**Non-Goals:** changing gate behaviour, fixing anything in `findings.md`, renaming tests (step 7) or
adding tests (step 8) in this round.

## Decisions

- **Specs follow the code, not the README.** Where they differ and the code is deliberate, the
  requirement states the code. Writing from the README would miss most behaviour.
- **Known bugs are left out**, even where that leaves a gap: no requirement says what happens to an
  underscore ID in a spec or a string where a list belongs.
- **Requirements are per behaviour, not per function**, so one test can carry one or two IDs.

## Code and README disagreements

Each decision below is a recommendation for the owner. None is applied yet.

| # | README says | What the code does | Recommended decision |
| --- | --- | --- | --- |
| 1 | "Publish this folder as its own repo ..., tag releases" | This is already its own published repo, and the workflow calls it | Code is right. Drop the publishing instruction |
| 2 | CI takes `gate: lint \| test \| rtm \| mermaid` | `action.yml` also passes `all` through, and has `require-commits` and `out` inputs | Code is right. Document `all` and both inputs |
| 3 | The action needs Python 3.11+; "nothing is installed" | True of the action itself, but `mermaid` needs Node and mermaid-cli from the caller, `test` needs the project's runtime, and `rtm` with required commits needs full git history (`fetch-depth: 0`) | Code is right. Say what the caller sets up |
| 4 | Local `pipeline-gates all` gives the "same checks as CI except the security scans" | CI requires commits on pull requests; `all` does only with `--require-commits` | Code is right. Show `all --require-commits` |
| 5 | Run locally with `uv tool install`, then `pipeline-gates all` | Works, and so does `python -P -m pipeline_gates`. Windows Smart App Control blocks uv's launcher (`AGENTS.md`) | Add the `python -P -m pipeline_gates` form, as AGENTS.md has it |
| 6 | "Dependencies: none. Python standard library only" | No Python packages, but `rtm` runs `git` and `mermaid` runs `npx mmdc` | Code is right. Name the external tools |
| 7 | `python -m unittest ...` "(28 tests)" | The file has 33 test methods | Drop the count (roadmap item 131); step 9 moves to pytest |
| 8 | A requirement counts only if a test with its ID "in the name" ran and passed | The class name counts too, any failing test with the ID fails it, and `--require-commits` also needs a commit | Code is right. Say "name or class name" and the other two rules |
| 9 | Config is each project's `tools/gates.toml` | `--config` picks another file and `--roots` replaces the spec roots | Code is right. Document both options |

## Test rename mapping

Proposed only. The class is unchanged in every row, and no ID goes into a class name. "Finding" marks
a test whose logic would have to change to prove what its name says; see `findings.md`.

| # | Old name | New name | Finding |
| --- | --- | --- | --- |
| 1 | `test_valid_speckit_spec_passes` | `test_REQ_510_valid_speckit_spec_passes` | T1 |
| 2 | `test_openspec_statement_wrapped_over_two_lines_is_joined_and_passes` | `test_REQ_502_openspec_statement_wrapped_over_two_lines_is_joined_and_passes` | |
| 3 | `test_speckit_statement_wrapped_over_two_lines_is_joined_and_passes` | `test_REQ_500_REQ_501_speckit_statement_wrapped_over_two_lines_is_joined_and_passes` | |
| 4 | `test_commas_inside_a_precondition_are_valid_ears` | `test_REQ_510_commas_inside_a_precondition_are_valid_ears` | T1 |
| 5 | `test_non_ears_statement_fails` | `test_REQ_509_non_ears_statement_fails` | |
| 6 | `test_shall_without_system_subject_fails` | `test_REQ_509_shall_without_system_subject_fails` | |
| 7 | `test_malformed_ids_fail_instead_of_being_skipped` | `test_REQ_504_REQ_513_malformed_ids_fail_instead_of_being_skipped` | |
| 8 | `test_four_digit_id_is_not_read_as_three_digit_id` | `test_REQ_503_REQ_504_four_digit_id_is_not_read_as_three_digit_id` | |
| 9 | `test_duplicate_ids_fail` | `test_REQ_512_duplicate_ids_fail` | |
| 10 | `test_missing_spec_root_raises` | `test_REQ_506_missing_spec_root_raises` | |
| 11 | `test_passing_tests_cover_both_requirements` | `test_REQ_523_REQ_554_passing_tests_cover_both_requirements` | |
| 12 | `test_failing_test_fails_the_gate` | `test_REQ_524_failing_test_fails_the_gate` | |
| 13 | `test_skipped_only_does_not_count_as_coverage` | `test_REQ_525_skipped_only_does_not_count_as_coverage` | |
| 14 | `test_errored_test_counts_as_failing` | `test_REQ_524_errored_test_counts_as_failing` | |
| 15 | `test_comment_in_a_test_file_no_longer_counts` | `test_REQ_525_comment_in_a_test_file_no_longer_counts` | T2 |
| 16 | `test_four_digit_test_id_is_not_read_as_three_digits` | `test_REQ_523_four_digit_test_id_is_not_read_as_three_digits` | |
| 17 | `test_js_style_names_and_class_names_count` | `test_REQ_523_js_style_names_and_class_names_count` | T3 |
| 18 | `test_orphan_ids_reported` | `test_REQ_530_orphan_ids_reported` | |
| 19 | `test_missing_junit_raises_with_guidance` | `test_REQ_521_missing_junit_raises_with_guidance` | |
| 20 | `test_refs_lines_including_squash_bullets_map_to_shas` | `test_REQ_526_refs_lines_including_squash_bullets_map_to_shas` | |
| 21 | `test_refs_line_ending_in_comma_continues_on_next_lines` | `test_REQ_527_refs_line_ending_in_comma_continues_on_next_lines` | |
| 22 | `test_require_commits_flags_untraced_requirement` | `test_REQ_528_require_commits_flags_untraced_requirement` | |
| 23 | `test_finds_nested_design_docs_with_mermaid_only` | `test_REQ_532_finds_nested_design_docs_with_mermaid_only` | |
| 24 | `test_error_summary_keeps_the_parse_error_and_drops_the_stack` | `test_REQ_535_error_summary_keeps_the_parse_error_and_drops_the_stack` | |
| 25 | `test_error_summary_falls_back_to_the_start_of_unknown_output` | `test_REQ_535_error_summary_falls_back_to_the_start_of_unknown_output` | |
| 26 | `test_no_design_docs_passes` | `test_REQ_533_no_design_docs_passes` | |
| 27 | `test_all_skips_cleanly_before_specs_are_switched_on` | `test_REQ_507_REQ_517_REQ_518_all_skips_cleanly_before_specs_are_switched_on` | |
| 28 | `test_all_passes_when_tests_pass_and_cover_every_requirement` | `test_REQ_515_REQ_529_all_passes_when_tests_pass_and_cover_every_requirement` | |
| 29 | `test_roots_flag_lints_a_folder_outside_the_config` | `test_REQ_545_roots_flag_lints_a_folder_outside_the_config` | |
| 30 | `test_specs_on_but_no_test_command_fails` | `test_REQ_516_specs_on_but_no_test_command_fails` | |
| 31 | `test_config_reads_all_sections` | `test_REQ_538_REQ_540_config_reads_all_sections` | |
| 32 | `test_run_line_uses_safe_path` | `test_REQ_551_REQ_SEC_505_run_line_uses_safe_path` | |
| 33 | `test_package_in_the_callers_repo_does_not_replace_the_gates` | `test_REQ_SEC_505_package_in_the_callers_repo_does_not_replace_the_gates` | |

## Partly proven

The name claims the ID, but these clauses have no assert, and `rtm` would still show OK. Recommended:
step 8 adds characterization tests for them, so the renamed tests stay unchanged.

| Rows | ID | Not asserted |
| --- | --- | --- |
| 5, 6 | REQ-509 | the file, line and ID in the report |
| 7 | REQ-504, REQ-513 | the file, line and accepted format |
| 8 | REQ-504 | the file and line |
| 9 | REQ-512 | that every place is listed |
| 10 | REQ-506 | that the message names the root |
| 11 | REQ-554 | the exit status |
| 13, 15 | REQ-525 | that the gate fails |
| 18 | REQ-530 | the warning, the list under the matrix, and not failing |
| 26 | REQ-533 | the OK message and exit status |
| 27 | REQ-507, REQ-517, REQ-518 | the SKIPPED message, and that no matrix is written |
| 28 | REQ-515, REQ-529 | a non-zero status passed through, the sort order, and writing on a failing run |
| 31 | REQ-538, REQ-540 | the JUnit patterns, and every default but the design folder |
| 32 | REQ-551 | the caller's Python, and PYTHONPATH on the action's source folder |

## Requirements no existing test proves

These need a characterization test in step 8: REQ-505, REQ-508, REQ-511, REQ-514, REQ-519, REQ-520,
REQ-522, REQ-531, REQ-534, REQ-536, REQ-537, REQ-539, REQ-541, REQ-542, REQ-543, REQ-544, REQ-546,
REQ-547, REQ-548, REQ-549, REQ-550, REQ-552, REQ-553, REQ-SEC-500, REQ-SEC-501, REQ-SEC-502,
REQ-SEC-503 and REQ-SEC-504. The class-name scenario of REQ-523 needs one too (finding T3).

## Review

One fresh review on Opus (read-only, 2026-12-21): APPROVE WITH CHANGES, 17 findings. One fix round,
not reviewed again.

- Requirements: REQ-500 limited to list items; REQ-506, 524, 526, 529, 532, 535, 544, 549, 551 and
  REQ-SEC-504 corrected; REQ-553 (failed gate named) and REQ-554 (passing result) added.
- This file: the partly proven table, disagreement rows 3 and 5, and row 11's second ID.
- `findings.md`: widened the old B9; added the merged-lines, skip-hides-failure, EARS
  backtracking, gate-settings and missing-folder entries.
- `tasks.md`: task 2.1 also covers the partly proven table.

## Risks / Trade-offs

- [The action requirements describe YAML, which the unit tests do not run] → step 8 has to run the
  action's script with `bash`, or read `action.yml`. Reading it proves less.
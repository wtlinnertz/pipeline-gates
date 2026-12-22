# Characterization tests

Evidence for task 2.1, 2026-12-21: 45 new tests, so the suite goes from 33 to 78. Each row is one break,
made alone in a scratch copy outside the repo, with only the named test run against it. All 92
breaks made their test fail; without a break every test passes (Windows, Python 3.14; Ubuntu, Python 3.12).

- The first run missed one break: the gate input substituted into the script. The REQ-SEC-503 test used a
  semicolon, which is only a syntax error there. It now uses a command substitution, and the break fails it.
- The composite action tests run the script from `action.yml` with bash, after filling in its expressions.
- The mermaid tests fake `npx`, so no test here renders a diagram. Checked once by hand: in an empty
  folder, `npx --no-install mmdc` exits 1 and downloads nothing.

| Test | File broken | Break | Fails with |
| --- | --- | --- | --- |
| `test_REQ_504_malformed_ids_carry_their_file_and_line` | `src/pipeline_gates/reqs.py` | line number lost | AssertionError |
| `test_REQ_504_malformed_ids_carry_their_file_and_line` | `src/pipeline_gates/reqs.py` | file lost | AssertionError |
| `test_REQ_505_folder_roots_are_searched_for_spec_md_and_file_roots_are_read` | `src/pipeline_gates/reqs.py` | search one level deep only | AssertionError |
| `test_REQ_505_folder_roots_are_searched_for_spec_md_and_file_roots_are_read` | `src/pipeline_gates/reqs.py` | read every .md file | AssertionError |
| `test_REQ_505_folder_roots_are_searched_for_spec_md_and_file_roots_are_read` | `src/pipeline_gates/reqs.py` | ignore a file root | AssertionError |
| `test_REQ_506_missing_root_fails_lint_and_rtm_and_is_named` | `src/pipeline_gates/reqs.py` | root not named | AssertionError |
| `test_REQ_506_missing_root_fails_lint_and_rtm_and_is_named` | `src/pipeline_gates/reqs.py` | missing root ignored | AssertionError |
| `test_REQ_507_lint_without_roots_prints_skipped` | `src/pipeline_gates/cli.py` | message not SKIPPED | AssertionError |
| `test_REQ_507_lint_without_roots_prints_skipped` | `src/pipeline_gates/cli.py` | skip exits 1 | AssertionError |
| `test_REQ_508_roots_without_requirements_fail_lint` | `src/pipeline_gates/cli.py` | empty roots accepted | AssertionError |
| `test_REQ_509_non_ears_report_has_file_line_and_id` | `src/pipeline_gates/lint.py` | line lost | AssertionError |
| `test_REQ_509_non_ears_report_has_file_line_and_id` | `src/pipeline_gates/lint.py` | ID lost | AssertionError |
| `test_REQ_509_non_ears_report_has_file_line_and_id` | `src/pipeline_gates/cli.py` | errors do not fail lint | AssertionError |
| `test_REQ_511_requirement_without_text_fails_lint` | `src/pipeline_gates/lint.py` | empty statement not reported as such | AssertionError |
| `test_REQ_512_every_place_of_a_duplicate_id_is_listed` | `src/pipeline_gates/lint.py` | only the first place listed | AssertionError |
| `test_REQ_513_malformed_id_report_has_file_line_and_format` | `src/pipeline_gates/lint.py` | line lost | AssertionError |
| `test_REQ_513_malformed_id_report_has_file_line_and_format` | `src/pipeline_gates/lint.py` | accepted format lost | AssertionError |
| `test_REQ_513_malformed_id_report_has_file_line_and_format` | `src/pipeline_gates/cli.py` | errors do not fail lint | AssertionError |
| `test_REQ_514_clean_lint_prints_the_count` | `src/pipeline_gates/cli.py` | count lost | AssertionError |
| `test_REQ_515_status_of_the_shell_command_is_passed_through` | `src/pipeline_gates/cli.py` | any failure becomes 1 | AssertionError |
| `test_REQ_515_status_of_the_shell_command_is_passed_through` | `src/pipeline_gates/cli.py` | no shell | AssertionError |
| `test_REQ_517_no_command_and_no_roots_prints_skipped` | `src/pipeline_gates/cli.py` | message not SKIPPED | AssertionError |
| `test_REQ_517_no_command_and_no_roots_prints_skipped` | `src/pipeline_gates/cli.py` | skip exits 1 | AssertionError |
| `test_REQ_518_rtm_without_roots_prints_skipped_and_writes_nothing` | `src/pipeline_gates/cli.py` | message not SKIPPED | AssertionError |
| `test_REQ_518_rtm_without_roots_prints_skipped_and_writes_nothing` | `src/pipeline_gates/cli.py` | matrix written on a skip | AssertionError |
| `test_REQ_519_roots_without_requirements_fail_rtm` | `src/pipeline_gates/cli.py` | empty roots accepted | AssertionError |
| `test_REQ_520_every_file_of_every_pattern_is_read` | `src/pipeline_gates/rtm.py` | only the first pattern read | AssertionError |
| `test_REQ_520_every_file_of_every_pattern_is_read` | `src/pipeline_gates/rtm.py` | ** not recursive | AssertionError |
| `test_REQ_520_every_file_of_every_pattern_is_read` | `src/pipeline_gates/rtm.py` | only the first file read | AssertionError |
| `test_REQ_522_truncated_result_file_is_named` | `src/pipeline_gates/rtm.py` | broken file ignored | AssertionError |
| `test_REQ_522_truncated_result_file_is_named` | `src/pipeline_gates/rtm.py` | file not named | AssertionError |
| `test_REQ_523_an_id_only_in_the_class_name_counts` | `src/pipeline_gates/rtm.py` | class name ignored | AssertionError |
| `test_REQ_525_skipped_only_and_no_test_fail_the_gate` | `src/pipeline_gates/rtm.py` | no passing test does not fail the gate | AssertionError |
| `test_REQ_525_skipped_only_and_no_test_fail_the_gate` | `src/pipeline_gates/rtm.py` | SKIPPED ONLY never used | AssertionError |
| `test_REQ_529_matrix_is_sorted_and_written_on_a_failing_run` | `src/pipeline_gates/rtm.py` | not sorted | AssertionError |
| `test_REQ_529_matrix_is_sorted_and_written_on_a_failing_run` | `src/pipeline_gates/rtm.py` | statement not shortened | AssertionError |
| `test_REQ_529_matrix_is_sorted_and_written_on_a_failing_run` | `src/pipeline_gates/cli.py` | matrix not written on a failing run | FileNotFoundError |
| `test_REQ_530_REQ_554_unknown_id_is_warned_about_and_listed_and_the_gate_passes` | `src/pipeline_gates/cli.py` | no warning | AssertionError |
| `test_REQ_530_REQ_554_unknown_id_is_warned_about_and_listed_and_the_gate_passes` | `src/pipeline_gates/rtm.py` | not listed under the matrix | AssertionError |
| `test_REQ_530_REQ_554_unknown_id_is_warned_about_and_listed_and_the_gate_passes` | `src/pipeline_gates/cli.py` | an unknown ID fails the gate | AssertionError |
| `test_REQ_530_REQ_554_unknown_id_is_warned_about_and_listed_and_the_gate_passes` | `src/pipeline_gates/cli.py` | a passing requirement does not exit 0 (REQ-554) | AssertionError |
| `test_REQ_531_history_that_cannot_be_read_fails_with_gits_message` | `src/pipeline_gates/rtm.py` | git failure ignored | AssertionError |
| `test_REQ_531_history_that_cannot_be_read_fails_with_gits_message` | `src/pipeline_gates/rtm.py` | git's message lost | AssertionError |
| `test_REQ_SEC_500_an_id_in_a_comment_is_not_coverage` | `src/pipeline_gates/rtm.py` | IDs in test file text count | AssertionError |
| `test_REQ_533_no_design_folder_prints_ok_without_node` | `src/pipeline_gates/cli.py` | OK not printed | AssertionError |
| `test_REQ_533_no_design_folder_prints_ok_without_node` | `src/pipeline_gates/mermaid.py` | Node needed with nothing to render | AssertionError |
| `test_REQ_534_every_document_is_rendered_and_the_broken_one_reported` | `src/pipeline_gates/mermaid.py` | stops at the first broken document | AssertionError |
| `test_REQ_534_every_document_is_rendered_and_the_broken_one_reported` | `src/pipeline_gates/mermaid.py` | render failure ignored | AssertionError |
| `test_REQ_536_missing_npx_fails_and_says_how_to_install_it` | `src/pipeline_gates/mermaid.py` | missing npx passes | AssertionError |
| `test_REQ_537_browser_settings_file_for_ci_and_local` | `src/pipeline_gates/mermaid.py` | CI file never used | AssertionError |
| `test_REQ_537_browser_settings_file_for_ci_and_local` | `src/pipeline_gates/mermaid.py` | CI file used locally | AssertionError |
| `test_REQ_537_browser_settings_file_for_ci_and_local` | `src/pipeline_gates/mermaid.py` | local file never used | AssertionError |
| `test_REQ_SEC_501_renderer_is_run_without_installing_it` | `src/pipeline_gates/mermaid.py` | npx may download | AssertionError |
| `test_REQ_SEC_502_ci_browser_settings_are_not_used_outside_ci` | `src/pipeline_gates/mermaid.py` | CI file used without CI | AssertionError |
| `test_REQ_538_every_setting_is_read_from_the_given_or_default_file` | `src/pipeline_gates/config.py` | JUnit setting ignored | AssertionError |
| `test_REQ_538_every_setting_is_read_from_the_given_or_default_file` | `src/pipeline_gates/config.py` | design folders ignored | AssertionError |
| `test_REQ_538_every_setting_is_read_from_the_given_or_default_file` | `src/pipeline_gates/cli.py` | --config ignored | AssertionError |
| `test_REQ_538_every_setting_is_read_from_the_given_or_default_file` | `src/pipeline_gates/config.py` | other default path | FileNotFoundError |
| `test_REQ_539_missing_config_fails_with_advice` | `src/pipeline_gates/config.py` | advice lost | AssertionError |
| `test_REQ_540_defaults_of_an_empty_file` | `src/pipeline_gates/config.py` | no default JUnit pattern | AssertionError |
| `test_REQ_540_defaults_of_an_empty_file` | `src/pipeline_gates/config.py` | default spec root | AssertionError |
| `test_REQ_540_defaults_of_an_empty_file` | `src/pipeline_gates/config.py` | default command | AssertionError |
| `test_REQ_540_defaults_of_an_empty_file` | `src/pipeline_gates/config.py` | no default design folder | AssertionError |
| `test_REQ_541_a_single_junit_string_is_one_pattern` | `src/pipeline_gates/config.py` | string read as characters | AssertionError |
| `test_REQ_542_invalid_toml_prints_the_parse_error` | `src/pipeline_gates/cli.py` | parse error not caught | TOMLDecodeError |
| `test_REQ_543_one_known_gate_is_required` | `src/pipeline_gates/cli.py` | any gate name accepted | KeyError |
| `test_REQ_543_one_known_gate_is_required` | `src/pipeline_gates/cli.py` | mermaid not accepted | AssertionError |
| `test_REQ_544_all_runs_in_order_and_stops_at_the_first_failure` | `src/pipeline_gates/cli.py` | wrong order | AssertionError |
| `test_REQ_544_all_runs_in_order_and_stops_at_the_first_failure` | `src/pipeline_gates/cli.py` | does not stop | AssertionError |
| `test_REQ_544_all_runs_in_order_and_stops_at_the_first_failure` | `src/pipeline_gates/cli.py` | status replaced by 1 | AssertionError |
| `test_REQ_546_version` | `src/pipeline_gates/cli.py` | name lost | AssertionError |
| `test_REQ_547_errors_are_printed_without_a_stack_trace` | `src/pipeline_gates/cli.py` | runtime error not caught | RuntimeError |
| `test_REQ_547_errors_are_printed_without_a_stack_trace` | `src/pipeline_gates/cli.py` | wrong status | AssertionError |
| `test_REQ_548_messages_are_prefixed_and_split_over_the_streams` | `src/pipeline_gates/cli.py` | everything on stdout | AssertionError |
| `test_REQ_548_messages_are_prefixed_and_split_over_the_streams` | `src/pipeline_gates/cli.py` | no prefix | AssertionError |
| `test_REQ_553_the_failed_gate_is_named` | `src/pipeline_gates/cli.py` | failed gate not named | AssertionError |
| `test_REQ_549_gate_runs_in_the_callers_folder_and_writes_the_matrix_to_out` | `action.yml` | out not passed on | FileNotFoundError |
| `test_REQ_549_gate_runs_in_the_callers_folder_and_writes_the_matrix_to_out` | `action.yml` | other default | FileNotFoundError |
| `test_REQ_549_gate_runs_in_the_callers_folder_and_writes_the_matrix_to_out` | `action.yml` | not the caller's folder | AssertionError |
| `test_REQ_549_gate_runs_in_the_callers_folder_and_writes_the_matrix_to_out` | `action.yml` | gate not required | AssertionError |
| `test_REQ_550_only_lowercase_true_requires_commits` | `action.yml` | any value requires commits | AssertionError |
| `test_REQ_550_only_lowercase_true_requires_commits` | `action.yml` | true does not require commits | AssertionError |
| `test_REQ_551_python_on_path_gets_the_actions_source_folder` | `action.yml` | PYTHONPATH on the wrong folder | AssertionError |
| `test_REQ_551_python_on_path_gets_the_actions_source_folder` | `action.yml` | not the caller's Python | AssertionError |
| `test_REQ_551_python_on_path_gets_the_actions_source_folder` | `action.yml` | no -P | AssertionError |
| `test_REQ_552_a_failing_gate_fails_the_step` | `action.yml` | failure swallowed | AssertionError |
| `test_REQ_SEC_503_shell_characters_in_inputs_are_not_run` | `action.yml` | out substituted into the script | AssertionError |
| `test_REQ_SEC_503_shell_characters_in_inputs_are_not_run` | `action.yml` | gate substituted into the script | AssertionError |
| `test_REQ_SEC_503_shell_characters_in_inputs_are_not_run` | `action.yml` | require-commits substituted into the script | AssertionError |
| `test_REQ_SEC_504_the_only_program_run_is_the_gates` | `action.yml` | pip install added | AssertionError |
| `test_REQ_SEC_504_the_only_program_run_is_the_gates` | `action.yml` | download added | AssertionError |
| `test_REQ_SEC_504_the_only_program_run_is_the_gates` | `action.yml` | another action added | AssertionError |

## Added after the branch review

The review of 2026-12-21 found clauses that no test proved. Five more tests cover them, so the suite is
now 83. With each break below, the whole suite passed before and exactly one test fails now.

| Test | File broken | Break |
| --- | --- | --- |
| `test_REQ_510_every_clause_type_in_any_letter_case_is_accepted` | `src/pipeline_gates/reqs.py` | WHERE not accepted |
| `test_REQ_510_every_clause_type_in_any_letter_case_is_accepted` | `src/pipeline_gates/reqs.py` | upper case required |
| `test_REQ_524_a_passing_test_does_not_hide_a_failing_one` | `src/pipeline_gates/rtm.py` | a passing test hides a failing one |
| `test_REQ_526_refs_starts_the_line_in_any_letter_case` | `src/pipeline_gates/rtm.py` | only `Refs:` accepted, not `REFS:` |
| `test_REQ_526_refs_starts_the_line_in_any_letter_case` | `src/pipeline_gates/rtm.py` | Refs accepted in the middle of a line |
| `test_REQ_526_older_commits_are_read` | `src/pipeline_gates/rtm.py` | only the newest commit read |
| `test_REQ_528_require_commits_flag_decides_whether_a_missing_commit_fails` | `src/pipeline_gates/cli.py` | the flag ignored in `run_rtm` |
| `test_REQ_528_require_commits_flag_decides_whether_a_missing_commit_fails` | `src/pipeline_gates/cli.py` | the flag ignored in `main` |

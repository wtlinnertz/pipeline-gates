# Tasks

Start only after the owner has decided the disagreement table and approved the rename mapping.

## 1. Test names

- [x] 1.1 Rename the 33 tests per `design.md` as one edit; verify `git grep -nw <old name>` finds nothing outside this change and the suite still passes.

## 2. Characterization tests

- [x] 2.1 Add a test for each requirement `design.md` lists as unproven or partly proven; show each one fails with the code broken in a scratch copy, record that in this change, and verify the suite passes.

## 3. Run the gates here

- [x] 3.1 Add the `pytest==9.2.0` test extra and set `tools/gates.toml`; verify `python -m pytest --junitxml=test-results/junit.xml` passes.
- [ ] 3.2 Add `self-test.yml`, the pytest install step and the `pip` entry in `dependabot.yml` without `npm`; verify the workflow files parse.
- [ ] 3.3 Apply the decided README rows and the test module's docstring; verify each documented command runs as written.
- [ ] 3.4 Run the pinned release's `all`; verify no gate prints `SKIPPED` and `rtm.md` shows no `NO TEST`.
- [ ] 3.5 Copy the `composite-action-safety` standard from the kit's `main` (f50c528), unchanged, and add its entry to `agent-os/standards/index.yml`; verify the copy is identical to the kit's file.

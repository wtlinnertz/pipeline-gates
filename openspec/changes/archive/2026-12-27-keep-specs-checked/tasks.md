# Tasks

Tests go through the command line, in temporary git repos with synthetic specs, on Linux and Windows.

## 1. Comparison with the base (REQ-566, REQ-567, REQ-518)

- [x] 1.1 Add refusal tests: roots emptied, the key or section missing, and the spec folders deleted too; a shortened list and a list that names another folder, with every missing ID named; `all` as well as `rtm`; a ref that is not there, with roots and without; a base file that is not TOML, not UTF-8 or has roots or a section of the wrong type; git missing, with empty roots. Verify each fails before 1.3 for the reason its rule names.
- [x] 1.2 Add tests that must keep passing: the same roots; specs moved with the roots; `specs` to `openspec/specs` with the old folder kept, and with it left without a spec file; a requirement removed; roots empty on both sides give SKIPPED; roots switched on; a base without a settings file; a base file with an unknown key and section; the other gates with a ref that is not there; a run in a subfolder. Verify they pass after 1.3.
- [x] 1.3 Add the option in `cli.py`, `base_roots` in `config.py` and `read_base_roots` in `rtm.py`. Verify the `Cli`, `NothingChecked` and `Traceability` tests pass.
- [x] 1.4 Describe the option in `README.md`. Verify by reading it against the spec delta.

## 2. Action (REQ-566)

- [x] 2.1 Add tests that run the script of `action.yml`: with a base branch it passes `--base refs/remotes/origin/<branch>`, without one it does not, a branch name with shell characters is not run, and a real run refuses dropped specs. Verify they fail before 2.2, but for the one without a base branch.
- [x] 2.2 Pass `github.base_ref` through `env:` in `action.yml`, and update `README.md` for the checkout. Verify the REQ-549 to REQ-552 and REQ-SEC-503 to REQ-SEC-505 tests pass.

## 3. All gates

- [x] 3.1 Run the whole suite on Windows. Verify nothing fails.
- [x] 3.2 With the work committed, run `lint --roots openspec/changes/keep-specs-checked/specs`, then `all --require-commits` as `AGENTS.md` says, once with this branch's `src` and `--base origin/main`, and once with the pinned release. Verify all exit 0.

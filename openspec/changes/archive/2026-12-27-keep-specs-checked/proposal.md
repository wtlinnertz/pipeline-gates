# feat(gates)!: keep every spec checked on a pull request

## Why

The spec roots in `tools/gates.toml` decide which specs the gates check. A pull request that changes them should
still have every requirement checked that the base branch checks (roadmap item 166).

## What Changes

- A new option `--base <ref>` for `rtm`, also used by the rtm step of `all`. It compares this run's spec roots with
  those in the settings file at that ref. Without the option nothing changes.
- **BREAKING**: on a pull request, the action passes the base branch in that option. So, on a pull request, `rtm` can
  start to fail when:
  - the base branch lists spec roots and the pull request has none;
  - a requirement that the base branch's roots find in the pull request's files is not found by its own roots;
  - the checkout does not hold the base branch, because it has no `fetch-depth: 0`. This also counts for a project
    whose spec roots are still empty, and for one that does not use `require-commits`;
  - the settings file on the base branch is not valid, or git is not found. Until now a project without spec roots
    needed no git;
  - the base branch has just switched its specs on, or moved them, and the checked-out commit is older than that. This happens
    when a workflow checks out the pull request's own head, or when an old run is started again. Updating the branch solves it.

These keep passing: the same roots; specs that move together with the roots; a second spec folder that takes over all the
requirements of the first; a requirement that is removed from its spec file; roots that are empty on both sides;
roots that are switched on for the first time.

Not in this change: an approval for other changes to `tools/gates.toml`, a version bump, a release.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gate-rtm`: new requirements REQ-566 (specs stay checked) and REQ-567 (a base that can't be read). REQ-518 changes:
  empty spec roots give SKIPPED only when neither of the two fails the gate.

## Impact

- Code: `src/pipeline_gates/` `cli.py`, `config.py`, `rtm.py`; `action.yml`.
- Tests: `tests/test_gates.py`. Docs: `README.md`.
- Dependencies: none added. No file that `.github/CODEOWNERS` lists is changed.
- Breaking rules, so the release that holds them needs a new major version.

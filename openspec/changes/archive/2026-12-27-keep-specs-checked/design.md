# Design

## Context

See `proposal.md` for why and the spec delta for the rules. Python 3.11 or later, standard library only, on Windows, Linux
and macOS. The action runs in a checkout that the caller made.

## Goals / Non-Goals

**Goals:** a pull request can't lower the number of requirements that are checked by changing the spec roots.

**Non-Goals:** the other settings in `tools/gates.toml`; requirements removed from the spec files themselves, which
the diff shows to the reviewer.

## Decisions

- **The comparison is by requirement ID, not by folder name.** Specs may move, and the runbook moves them once from
  `specs` to `openspec/specs`. Comparing the lists of folders would refuse both.
- **The base's roots are applied to the current files, with `spec_files` and `parse_file`.** Not with `load`, which fails for a
  root without specs: an old folder that is left empty is no error. Reading the base's own spec files would refuse a pull request that
  removes a requirement on purpose. A base root that no longer exists here is left out.
- **No spec roots at all is its own check**, so it also fails when the spec folders are gone and no ID is left to
  compare.
- **The action passes the ref; the gates don't read `GITHUB_BASE_REF`.** Tests that run the gates in temporary repos on
  CI would inherit that variable. The action gives the full name,
  `refs/remotes/origin/<branch>`, which can only mean the base branch. The branch name goes through `env:`, as `composite-action-safety.md` asks.
- **The comparison is in `rtm`, not in `lint`.** `rtm` already uses git. The action passes the ref to every
  gate, as it does `--require-commits`, and the others ignore it.
- **`git ls-tree <ref> -- <settings path>`, then `git cat-file blob <id>`.** `ls-tree` tells the two cases apart that `git
  show` does not: a ref that can't be read is an error, and a missing file is an empty answer. Its paths are relative
  to the current folder, as the settings path is. The program comes from `find_program`. The output is read as bytes and
  decoded as UTF-8, because the Windows default is another encoding.
- **Only the roots are read from the base's file.** The strict check of unknown keys (REQ-558) would block the pull request that moves
  to a stricter release and cleans up the file. `_check` is reused for the roots alone, so the type message is the same.
- **All errors are a `ValueError` or a `RuntimeError`**, which the command line prints without a stack trace (REQ-547).

## Risks / Trade-offs

- [A caller runs `rtm` without `fetch-depth: 0`] → It fails and says to set it.
- [The base's settings file is damaged] → Every pull request fails, also the one that repairs it. The owner has to
  repair it on the base branch. The gates already fail on such a file, so it can hardly get there.
- [A pull request changes the place of the settings file] → The base has no file at the new path, so there is nothing to
  compare. The action always uses the default path, so this is only for local runs with `--config`.
- [A base branch that is ahead of the checked-out commit] → GitHub's merge commit usually holds both, but not when a run is
  started again later, or when a workflow checks out the head itself. If the base changed its roots since, `rtm` can fail
  until the branch is updated.

## Migration Plan

Callers pin a commit SHA, so nothing changes until they move to the release that holds this. To roll back, a caller pins
the earlier SHA again.

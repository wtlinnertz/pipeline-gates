# feat(gates)!: count only real claims to a requirement

## Why

`rtm` ties a requirement to a test by the ID in the test's name, and to a commit by the ID on a `Refs:` line. It should
count an ID only where someone put it to make that claim. Three rules get stricter.

- An ID in a pytest parameter no longer counts. For `test_REQ_001_x[REQ-002]` only REQ-001 does, because the brackets
  hold test data. An ID in the function's name, in the class name or anywhere in a name such as `[REQ-001] greets` or
  `REQ-001[windows]` counts as before.
- A `Refs:` line counts only if it holds nothing but full requirement IDs, separated by commas or spaces. A comma at the
  end is fine and continues the list on the next line, which follows the same rule.
- A commit counts only if it changes a file. A merge is compared with its first parent.

With `--require-commits`, the message for a requirement without a commit now says all this. `rtm` on Windows also no
longer stops on a commit message with a character outside the system's code page, such as a curly quote.

Read this list before you upgrade. These can start to fail:

- a requirement whose only passing test names it in a pytest parameter or in the parameter's `id=`, or in the same place
  in another tool's test name, such as `greets[REQ-001]`
- with `--require-commits`, a requirement whose only `Refs:` line has something else on it: other words, a full stop, an
  issue number or a malformed ID. The same goes for a line that continues a `Refs:` list, and the list ends there
- with `--require-commits`, a requirement whose only commit is empty, such as one made to add a forgotten `Refs:` line,
  or is a merge that leaves the first parent's files as they were

The way out for a test is to put the ID in the test function's name, or anywhere outside the brackets. For a commit, name
the ID on a clean `Refs:` line in a new commit that changes a file. Old commits can stay as they are.

One thing gets looser: a parameter with an ID no longer marks that requirement FAILING TEST or gives the warning about an
ID that no spec defines. `test` still stops on the failed test.

## What Changes

- **BREAKING**: `rtm` reads no ID from the parameters in a test name that is an identifier followed directly by a
  bracket that runs to the end of the name.
- **BREAKING**: `rtm` records no ID from a `Refs:` line, or a line that continues one, that holds anything but full
  requirement IDs, commas and spaces. The lines of the list before it still count.
- **BREAKING**: `rtm` records no ID for a commit whose files are the same as its first parent's.
- The NO COMMIT message says what a commit needs to count.
- `rtm` reads commit messages as UTF-8 on every system.

Not in this change: a version bump, a release, any pin.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gate-rtm`: REQ-523 leaves out parameters, and REQ-530 follows it. REQ-526 and REQ-527 count only lines that hold
  nothing but IDs. REQ-528 has a message that helps. New requirement REQ-580 (the commit must change a file).

## Impact

- Code: `src/pipeline_gates/rtm.py`.
- Tests: `tests/test_gates.py`. Docs: the paragraph on coverage and commits in `README.md`.
- Dependencies: none added. `.github/CODEOWNERS` names none of these files on a line of its own.
- Breaking rules, so the release that holds them needs a new major version.

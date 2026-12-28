# feat(gates)!: read every requirement or say which one wasn't

## Why

The gates read a requirement in two layouts: a list item that starts with its ID, and a `### Requirement:` heading with
the statement under it. A requirement in any other layout was skipped, and nobody was told. Now `lint` tells you.

- A spec that names a requirement ID must define it. If no requirement with that ID was read from any spec, `lint`
  fails and lists the ID with every place that names it. It recognizes the ID in any letter case, with any dash, an
  underscore, a space or nothing between the parts, and also in a table, a quote or a code block.
- With `--roots`, an ID that the spec roots in `tools/gates.toml` define is known too. One change's specs can name a
  requirement that only the main specs hold.
- A heading that reads `Requirement:` must give a requirement. If none was read from it, `lint` names its file and line.
- A fenced code block is an example. Nothing in it is read as a requirement, and it ends the statement above it.
- A statement must be filled in. `lint` refuses one whose system or response is only a placeholder such as `<name>` or
  `[action]`, `TBD`, `TBC`, `TODO` or punctuation. It refuses a WHILE, WHEN, WHERE or IF clause that is only a
  placeholder. It also refuses a statement with an open point: `TBD`, `TBC` or `NEEDS CLARIFICATION` in capitals.

A spec file that starts with a byte order mark is now read like any other.

Read this list before you upgrade. These can start to fail:

- a spec that names an ID it doesn't define: an example, a removed requirement or one from another repo
- a requirement in a layout the gates don't read, which was skipped until now
- a requirement heading without an ID
- a requirement that stands only in a code block, or after a code fence that nobody closed
- a statement with an open point, or one that went on after a code block
- a requirement on the first line of a file with a byte order mark, which is now checked like the others

The way out: write the requirement in one of the two layouts, with its whole statement before any code block. Close the
fence. Take out an ID that nothing defines, or use one that your specs do define. Fill in the statement. A requirement
that is read for the first time may also need a test and a commit.

## What Changes

- **BREAKING**: `lint` fails on an ID that is named in a spec and read from none.
- **BREAKING**: `lint` fails on a requirement heading from which nothing was read.
- **BREAKING**: `lint` and `rtm` read no requirement from a fenced code block.
- **BREAKING**: `lint` fails on a statement with a part that nobody filled in.
- `lint` and `rtm` ignore a byte order mark at the start of a spec file.
- With `--roots`, `lint` also knows the IDs of the configured spec roots that exist.

Not in this change: a version bump, a release, any pin.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `requirement-parsing`: new requirements REQ-592 (code blocks) and REQ-593 (byte order mark). REQ-500, REQ-501 and
  REQ-502 follow REQ-592.
- `gate-lint`: new requirements REQ-590 (an ID that was read nowhere), REQ-591 (a heading that nothing was read from) and
  REQ-594 (a statement nobody filled in). REQ-510 follows REQ-594.
- `gate-rtm`: the scenarios of REQ-523 use IDs that this repo defines, because REQ-590 asks for that. Its rule stays.

## Impact

- Code: `src/pipeline_gates/reqs.py`, `src/pipeline_gates/lint.py` and `src/pipeline_gates/cli.py`.
- Tests: `tests/test_gates.py`. Docs: the "Specs" bullet in `README.md` and the text at the top of `reqs.py`.
- Dependencies: none added. `.github/CODEOWNERS` names none of these files on a line of its own.
- Breaking rules, so the release that holds them needs a new major version.

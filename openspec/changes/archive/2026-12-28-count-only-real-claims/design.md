# Design

## Context

See `proposal.md` for why and the spec delta for the rules. Python 3.11 or later, standard library only, on Windows,
Linux and macOS.

`read_junit` looks for IDs in each test case's name and class name. `read_git_log` runs one `git log` and hands its text
to `parse_git_log`, which returns the commits for each ID.

## Goals / Non-Goals

**Goals:** the three rules in `rtm.py`, with one `git log` call as today and the input format of `parse_git_log` kept.

**Non-Goals:** a setting to go back to the old rules, support for other tools' parameter syntax.

## Decisions

- **The name's shape decides what is a parameter.** JUnit XML has no field for parameters. pytest writes
  `function[parameters]`, and a function's name is an identifier. So the test is `str.isidentifier` on the part before the
  first bracket, plus a closing bracket at the end of the name. Matching the last pair of brackets was rejected,
  because parameters can hold `]`. `REQ-001[windows]` isn't of this shape, because an identifier has no hyphen.
- **A name of that shape from another tool follows the same rule.** The file doesn't say which tool wrote it.
- **One pattern checks a whole line.** It takes one or more full IDs with a comma, spaces or both between them and at
  most a comma at the end. A line that starts with `Refs:` is checked after the colon, also where the line before it ended in a comma. Leaving
  out only the bad parts of a line was rejected: "Refs: REQ-001 is not done" has a good ID too.
- **Trees are compared inside the one log.** The format gets `%T` (tree) and `%P` (parents). The log already holds every
  ancestor of the current commit, so the first parent's tree is in it. Git gives equal contents and modes the same tree
  ID. A `git diff` for each commit was rejected: it is slow, and diff settings can change what it shows.
- **A commit without a parent is compared with the empty tree.** Its ID is fixed, one for SHA-1 and one for SHA-256
  repositories. In a shallow clone git shows the oldest commits without parents, so they follow the same rule and count
  when they hold a file.
- **`--no-show-signature` on the call.** With `log.showSignature` set, git writes lines of its own before a commit's
  record, and its ID can't be matched with its children's parent.
- **The log is read as UTF-8**, which is what git writes unless it is set to something else. Python's default on Windows
  can be a code page that can't read every message. A byte that isn't UTF-8 becomes a replacement character.
- **Each record from git ends in NUL (`-z`).** A commit message can't hold that character, so the hash, tree and parents
  always come from git itself. `read_git_log` then writes the records that count in the format `parse_git_log` reads.

## Risks / Trade-offs

- [A requirement loses its only test or commit on upgrade] → The proposal lists the cases and the way out, and the NO
  COMMIT message says what is needed.

## Migration Plan

Callers pin a commit SHA, so nothing changes until they move to the release that holds this. Before that, a caller can run
the new version of `rtm --require-commits` on its repository and fix what it names. To roll back, a caller pins the
earlier SHA again.

# Design

## Context

See `proposal.md` for why and the spec deltas for the rules. Since REQ-557 every pattern needs a JUnit result file, and
since REQ-570 every matching file must be readable. Both gates read files through `read_result`, which returns `None` for XML
with another root.

## Goals / Non-Goals

**Goals:** a suite that left no test case, or results the gates don't read, stops the gate with a message that says what to do.

**Non-Goals:** reading other formats, a list of formats in the settings, a check of how many tests a suite should have.

## Decisions

- **A test case is enough, it doesn't have to pass.** Some suites skip everything on one system. Asking for a passed test in
  each pattern would fail those. REQ-561 still asks for one passed test in all files together.
- **The rule is for each pattern, not for each file.** Tools that write one file for each class or package can write a file
  without tests in a good run. The cost: two suites that share one wide pattern are seen as one.
- **Without any test case, only REQ-561 speaks.** Naming every pattern as well would say the same thing twice.
- **A file that was refused doesn't make its pattern empty.** It may hold the tests, and its own message is enough.
- **Another format is refused, whatever its tests did.** Looking for a failure in it would take a reader for each format, and
  tests that passed in such a file count for nothing either, without a word.
- **The formats are a fixed list of XML roots.** Any other root is still left out, because a pattern may match a coverage
  report. The namespace is ignored, because TRX has one.
- **The check is in `read_result`, as a `ValueError`.** So both gates have it, the clean start leaves such a file alone, and
  a missing result isn't reported beside it, as with an unreadable file.

## Risks / Trade-offs

- [A tool writes JUnit XML and its own format into one folder] -> The gate stops until the pattern is narrowed. The message
  says so.

## Migration Plan

Callers pin a commit SHA, so nothing changes until they move to the release that holds this. To roll back, a caller pins the
earlier SHA again.

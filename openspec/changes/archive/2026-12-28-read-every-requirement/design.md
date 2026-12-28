# Design

## Context

See `proposal.md` for why and the spec deltas for the rules. Python 3.11 or later, standard library only, on Windows,
Linux and macOS.

`parse_file` reads one spec file and returns its requirements and malformed IDs. `load` does that for every root and
stops both `lint` and `rtm` when a file gave nothing. `lint` checks what `load` returns.

## Goals / Non-Goals

**Goals:** `lint` accounts for every ID that a spec names. The two layouts and what `parse_file`, `load` and `lint` return
stay as they are.

**Non-Goals:** a third layout, a list of layouts to refuse, a setting to turn a rule off.

## Decisions

- **Look for the ID, whatever stands around it.** One pattern finds every ID in a spec, and `lint` subtracts the IDs that
  were read. A pattern for each wrong layout was rejected, because the next layout would be missed.
- **IDs are compared in one form:** capitals, with one hyphen between the parts. The pattern takes any run of dashes,
  underscores, white space and characters without width between the parts. Underscores
  around an ID belong to Markdown's bold or italic. With a letter or digit on their other side, as in a test's name, they
  make the ID part of a longer word.
- **An ID that overlaps a malformed word is left out.** REQ-504 reports that word already.
- **The new check runs before `load`.** `load` stops at a file from which nothing was read. The IDs in that file are
  what its author needs to see, so they are printed first. Each spec file is parsed twice for this, which costs little.
- **`rtm` doesn't report any of this**, as it doesn't report malformed IDs today. `all` runs `lint` first. The change
  adds no message to `rtm`, but the parser is shared, so `rtm` also takes no requirement from a code block.
- **The lines of a code block are blanked, and the line numbers stay.** A blank line already ends a statement and defines
  nothing, so the rest of the parser needs no change. Under a requirement heading the parser already passes over blank lines to
  the first paragraph, so it passes over a code block too. The searches for IDs and for
  malformed IDs look at the lines before they are blanked, so REQ-504 stays as it is.
- **A fence may be indented by any width and may open a list item.** Markdown sets limits that depend on the list around
  it. If a file is read differently here than Markdown would, a requirement is read that is an example, or its ID is
  reported. Neither is silent.
- **With `--roots`, the configured roots only add known IDs.** Their files are not checked. A configured root that doesn't
  exist is passed over, as `rtm` does for the base's roots, because the option is there to replace the configured ones.
- **`EARS` stays one pattern**, with names for the system and the response. A second pattern would drift from the first.
  A clause that is only a placeholder is looked for in the text before SHALL, and it ends where the next clause or the system begins, because a clause may hold commas.
- **A placeholder with an address after it is a link.** `[text](address)` counts as text.

## Risks / Trade-offs

- [A spec names an ID on purpose that it doesn't define] → The proposal lists the cases and the way out. A list of
  exceptions was rejected: a requirement could disappear into it.
- [Three digits after the word "req" look like an ID] → `lint` names the place, and another word solves it.
- [A delta that renames an ID names one that no spec defines yet] → `lint` reports it with `--roots`. Keep the ID when a
  requirement gets a new title.

## Migration Plan

Callers pin a commit SHA, so nothing changes until they move to the release that holds this. Before that, a caller can run
the new version of `lint` on its repository and fix what it names. To roll back, a caller pins the earlier SHA again.

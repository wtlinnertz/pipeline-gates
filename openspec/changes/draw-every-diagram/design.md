# Design

## Context

See `proposal.md` for why and the spec delta for the rules. mermaid-cli finds the diagrams in a Markdown file with one regular
expression: at the start of a line, after blanks or none, three characters that are each a backtick or a colon, `mermaid`, only
blanks up to the end of the line, and later a line that ends in three such characters, with blanks after them or none. It draws one SVG for each match, beside the
output file. Versions 11.4.0 and 12.2.0 have the same expression and the same file names. It reads a file as Markdown only
when its name ends in `.md` or `.markdown` in lowercase, and takes any other file as one diagram.

## Goals / Non-Goals

**Goals:** a pass means that mermaid-cli passed over none of the blocks that the gate counted.

**Non-Goals:** a Markdown parser, a check of how a diagram looks, a change to how the renderer is found or started.

## Decisions

- **Count, then compare with the SVG files.** The gate doesn't copy the renderer's expression, which could change. It
  counts more loosely and looks at what was written. The renderer's log text also has a number, but its wording is no contract.
- **The gate's pattern is at least as wide as the renderer's.** Each match of the renderer starts on a line that the gate
  counts too. Its opening ends in a line end, so one line holds no two of them, and the gate counts a line once. So the renderer can never draw more than the gate counts, and equal
  numbers mean that no block was passed over. Whoever narrows the pattern must keep that.
- **A temporary folder for each document.** It starts empty, so an SVG in it belongs to that document.
- **A copy only where the renderer needs one.** A document whose Markdown ending the renderer doesn't know is copied, byte for
  byte, to a `.md` file in that folder. Every other document is still read in place, so the renderer's messages stay
  the same. The report names the document, never the copy.
- **An `.svg` output for a whole diagram.** For such a file mermaid-cli would write SVG text to an `.md` output, and no
  `.svg` file would exist.
- **`check` returns its errors and the number of diagrams drawn.** `run_mermaid` needs that number for its message, and
  zero without an error means there was nothing to draw.

## Risks / Trade-offs

- [A good diagram in a form that the renderer passes over now fails] → The message gives the lines and the way to
  write a block, and the proposal lists the forms.
- [A line of text with a fence and then the word mermaid counts as a block, and so does a class with that name] → It is a loud mistake with an easy way out.
  A diagram that nobody drew isn't.
- [A later mermaid-cli could name its files differently] → Then nothing is counted as drawn and the gate fails, so nobody
  misses it.
- [`.markdown` and `.mdx` files must now be UTF-8] → The gate already asks that of `.md` files,
  and its message now names the file.

## Migration Plan

Callers pin a commit SHA, so nothing changes until they move to the release that holds this. Before that, a caller can run
the new version of `mermaid` on its repository and fix what it names. To roll back, a caller pins the earlier SHA again.

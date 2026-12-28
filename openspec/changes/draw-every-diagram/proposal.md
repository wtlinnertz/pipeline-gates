# feat(gates)!: fail when a diagram wasn't drawn, and say SKIPPED when there is none

## Why

The `mermaid` gate asks mermaid-cli to draw the diagrams in your design docs and trusts its exit code. But mermaid-cli
passes over every block that isn't written the way it expects, and still exits 0. So the gate could print OK for a diagram
that nobody drew. Now the gate counts the diagrams itself and fails when mermaid-cli drew another number.

- The message names the document, how many of its diagrams were drawn and the line on which each one starts.
- The gate also reads files that end in `.markdown`, `.mdx`, `.mmd` or `.mermaid`, and it ignores the letter case of the
  ending. A `.mmd` or `.mermaid` file is one whole diagram.
- With no diagram at all, the gate prints `SKIPPED` and names the design folders. It printed OK before. When it did draw
  something, it says how many: `mermaid: OK, diagrams drawn: 3`.

Read this list before you upgrade. These can start to fail, also when the diagram itself is good:

- a block in a quote, or directly after a bullet
- a block that opens with four or more backticks or colons, or with tildes
- a block with a space, a capital letter or braces in its opening line, such as ```` ``` mermaid ````, ```` ```Mermaid ```` or ```` ```{mermaid} ````
- a block with a title or anything else after `mermaid`
- a block with text after its closing fence, or one that nobody closed
- a line of text with three backticks, tildes or colons and then the word `mermaid`, when only spaces or punctuation stand
  between them and no backtick follows. A diagram with a class named `mermaid`, as in `A:::mermaid`, has such a line.
- a broken diagram in a file that ends in `.markdown`, `.mdx`, `.mmd`, `.mermaid` or `.MD`, or in a document whose only
  blocks open with `:::mermaid`. The gate didn't look at these files before. Any diagram in them, also a good one, now needs
  Node.js and mermaid-cli.
- a file that ends in `.markdown`, `.mdx` or `.MD` and isn't UTF-8, also without a diagram

The way out: open the block with ```` ```mermaid ```` alone on its line, close it with ```` ``` ```` alone on its line, and take
it out of the quote or put it on the line below the bullet. Three colons work too, in place of the backticks. In a line of
text, write the opening in a code span. Give the class another name, and save the file as UTF-8.

A script that looks for `mermaid: OK` finds `SKIPPED` when there are no diagrams. The exit code is still 0.

## What Changes

- **BREAKING**: the gate fails when mermaid-cli didn't draw every mermaid block of a document.
- **BREAKING**: the gate checks `.markdown`, `.mdx`, `.mmd` and `.mermaid` files too, and every ending in any letter case.
- **BREAKING**: with no diagram the gate prints `SKIPPED` in place of `OK`, and a pass says how many diagrams were drawn.

Not in this change: a version bump, a release, any pin, a test in CI with the real renderer.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gate-mermaid`: REQ-600 is new and compares the diagrams drawn with the diagrams counted. REQ-532 covers more files,
  REQ-533 says SKIPPED, and REQ-SEC-506 allows a copy with a fixed name.

## Impact

- Code: `src/pipeline_gates/mermaid.py` and `src/pipeline_gates/cli.py`.
- Tests: `tests/test_gates.py`. Docs: `README.md`.
- Dependencies: none added. `.github/CODEOWNERS` names none of these files on a line of its own.
- Breaking rules, so the release that holds them needs a new major version.

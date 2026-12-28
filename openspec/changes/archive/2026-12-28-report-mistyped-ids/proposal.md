# feat(gates)!: report an ID with the wrong number of digits however it is typed

## Why

A requirement ID has exactly three digits. `lint` told you about a wrong one only when it was written `REQ-` or `REQ_` in
capitals. Write `REQ01` or `req-01` and nobody said a word. Now `lint` reports it in any letter case, with a
dash, an underscore, a space or nothing between its parts, and prints the word as you typed it.

It reports three kinds of word:

- `REQ` and a number that hasn't three digits, or that runs on into letters: `REQ01`, `req-0022`, `REQ 7`, `req-002a`.
  The same goes with `SEC` between them. A letter in any script counts, so put a space between an ID and Japanese text.
- `REQ`, a hyphen or underscore and another family with a digit in or after it, such as `req-perf-001`. In lowercase that
  includes a name such as `req_v2`.
- what it reported before, such as `REQ-PERF-001` or `REQ-abc`.

Three digits in another form, such as `req-001` or `REQ001`, still name REQ-001, and `lint` reports them only when no spec
defines it. Words without a digit, such as `req-id` or `required`, are left alone.

A spec that holds such a word can start to fail. The way out: write the ID with three digits, or take the word out. Look
out for prose too, because "5 req 10 ms" and a variable named `req_1` read like IDs. Write "5 requests in 10 ms" there and
give the variable another name.

## What Changes

- **BREAKING**: `lint` fails on a word that is meant as a requirement ID and has the wrong number of digits or letters
  after its number, in any letter case and with any separator that `lint` knows. The same goes for another family with a
  digit, after a hyphen or underscore.
- One word gives one message, the same as today: the file, the line, the word and the accepted form.

Not in this change: a version bump, a release, any pin.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `requirement-parsing`: REQ-504 covers an ID in any letter case and with any separator.

## Impact

- Code: `src/pipeline_gates/reqs.py`.
- Tests: `tests/test_gates.py`. Docs: the "Specs" bullet in `README.md` and the text at the top of `reqs.py`.
- Dependencies: none added. `.github/CODEOWNERS` names none of these files on a line of its own.
- A breaking rule, so the release that holds it needs a new major version.

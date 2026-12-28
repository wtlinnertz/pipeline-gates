# Design

## Context

See `proposal.md` for why and the spec delta for the rule. `reqs.py` has three patterns for one question: one for a word that
looks like an ID, one that says whether such a word is valid, and one for an ID however it is typed. Only the last knows
all the separators.

## Goals / Non-Goals

**Goals:** one pattern for malformed words, which shares its start and its separators with the pattern for IDs.

**Non-Goals:** a change to REQ-590, to the message of REQ-513 or to what `rtm` reads in test names and commits.

## Decisions

- **One pattern matches only malformed words.** It replaces the candidate pattern and the check for a valid word, and both
  go away. A word gives one match, so it gives one message. The same pattern takes malformed words out of a line before
  the search for IDs, as before, so REQ-590 never reports the same word again.
- **The start and the separators are written once** and used by both patterns. The next separator goes in one place.
- **Capitals keep their wider rule.** `REQ-` in capitals with other letters or digits after it is reported today and stays so.
  In another letter case a digit is needed, because `req-id` and `req_body` are ordinary names.
- **The digit may stand anywhere in or after the family.** `req-perf001` is as much a mistyped ID as `req-perf-001`. The
  price is that a name such as `req_v2` is reported too. It is a loud mistake with an easy way out, a skipped requirement
  isn't.
- **A letter after the number counts only when it is directly after it.** A link's address such as `#req-001-order` holds
  a good ID, so it isn't reported.
- **The specs describe the wrong forms in words.** The rule would report them in the specs of this repo too.

## Risks / Trade-offs

- [Prose such as "5 req 10 ms" or a name such as `req_1` is reported] → The message shows the word and its line, and the
  proposal says what to write.

## Migration Plan

Callers pin a commit SHA, so nothing changes until they move to the release that holds this. Before that, a caller can run
the new version of `lint` on its repository and fix what it names. To roll back, a caller pins the earlier SHA again.

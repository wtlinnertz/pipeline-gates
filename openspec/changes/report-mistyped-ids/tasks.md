# Tasks

Tests are in `tests/test_gates.py`, in temporary folders with synthetic data, through the command line. Each refusal test is
shown failing first, for the reason its rule names. A test that passes from the start is shown to fail once with the code
broken on purpose.

## 1. Malformed IDs however they are typed (REQ-504)

- [x] 1.1 Add refusal tests: one, two and four digits, with and without SEC, in lowercase and with each kind of separator or none, letters after the number, another family in lowercase with a hyphen, an underscore or nothing before its number, in bold and in a code block. Each gives one message with the word as typed. Verify each form fails before 1.4, except the ones reported today, which get the check of 1.2.
- [x] 1.2 Add tests for what isn't malformed: three digits in another form, both defined and not, words without a number, a test's name, a link's address. Verify each fails with the code broken on purpose.
- [x] 1.3 Change `test_REQ_590_what_is_not_an_unread_id`: it says that `REQ0091` and `REQ009x` aren't reported, and now they are. They move to the test of 1.1. Verify they fail there before 1.4.
- [x] 1.4 Replace the candidate pattern and the check for a valid word in `reqs.py` with one pattern for malformed words. Verify the tests of 1.1 to 1.3 pass, and no unused code is left.
- [x] 1.5 Update the "Specs" bullet in `README.md` and the text at the top of `reqs.py`. Verify by reading both against the spec delta.

## 2. All gates

- [ ] 2.1 Run the whole suite on Windows. Verify nothing fails.
- [ ] 2.2 With the work committed, run `all --require-commits --base origin/main` with `PYTHONPATH` on this branch's `src` in place of the pinned release. Verify it exits 0.

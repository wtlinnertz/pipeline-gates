# Spec Delta

## MODIFIED Requirements

### Requirement: REQ-504 Malformed IDs are reported
IF a spec line holds a word made of REQ and one of these, THEN THE parser SHALL report it once as malformed with its file and line.

- any case, separators of REQ-590: optional SEC, and a number without three digits or with a letter directly after
- any case: a hyphen or underscore, and a family other than SEC with a digit
- capitals: a hyphen or underscore, and anything but three digits, or SEC, such a separator and three digits

Source: `src/pipeline_gates/reqs.py` (`parse_file`)

#### Scenario: Two digits, four digits, other family
- **WHEN** a spec holds an ID with two or four digits, or with a family part other than SEC
- **THEN** each is reported as malformed

#### Scenario: Any way to type it
- **WHEN** an ID with one, two or four digits, with or without SEC, is in lowercase, or has a space, an en dash, an underscore or nothing between its parts
- **THEN** it is reported once, as it was typed

#### Scenario: Letters after the number
- **WHEN** an ID has a letter directly after its number, whatever the number's length and in any letter case
- **THEN** it is reported once, with the letter

#### Scenario: Another family in lowercase
- **WHEN** a word in lowercase is made of the prefix, a hyphen or underscore, a family other than SEC and a number, with a hyphen, an underscore or nothing before the number
- **THEN** it is reported once

#### Scenario: Three digits in another form
- **WHEN** an ID with three digits is in lowercase, or has underscores, spaces, dashes or nothing between its parts
- **THEN** it is not malformed, and REQ-590 decides whether it is reported

#### Scenario: Nothing between SEC and the digits
- **WHEN** a word in capitals starts with the prefix and a hyphen, and has nothing between SEC and three digits
- **THEN** it is reported as malformed, as before

#### Scenario: Not an ID
- **WHEN** a spec holds `req-id`, `req_body`, `request`, `required` or a test's name such as `test_REQ_01_x`
- **THEN** none of them is reported

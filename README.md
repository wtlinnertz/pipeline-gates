# pipeline-gates

The gate logic for every project built with the AI dev pipeline. Publish this folder
as its own repo (for example `<org>/pipeline-gates`), tag releases, and projects call it
from their thin `pipeline-gates.yml` workflow pinned to a commit SHA. Fix a gate here
once; Dependabot offers the new SHA to every project.

- **CI:** `uses: <org>/pipeline-gates@<sha>` with `gate: lint | test | rtm | mermaid`.
  Needs Python 3.11+ set up first. Runs from the action folder; nothing is installed.
- **Locally:** `uv tool install git+https://github.com/<org>/pipeline-gates@<tag>`,
  then `pipeline-gates all` in a project. Same checks as CI except the security scans.
- **Config:** each project's `tools/gates.toml`.
- **Dependencies:** none. Python standard library only.
- **Tests:** `python -m unittest discover -s tests -v` (28 tests).

Coverage is read from JUnit XML test results, not from text in test files: a
requirement counts only if a test with its ID in the name ran and passed.

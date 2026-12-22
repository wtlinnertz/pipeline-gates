# pipeline-gates

The gate logic for every project built with the AI dev pipeline. Projects call it from
their thin `pipeline-gates.yml` workflow, pinned to a commit SHA. Fix a gate here once;
Dependabot offers the new SHA to every project.

- **CI:** `uses: wtlinnertz/pipeline-gates@<sha>` with `gate: lint | test | rtm | mermaid | all`.
  Two optional inputs, both for `rtm`: `require-commits: "true"` makes every requirement need a
  commit, and `out` sets where the matrix is written (default `rtm.md`).
- **What the caller sets up:** Python 3.11+. The action runs from its own folder and installs
  nothing, so also set up:
  - for `test`, the project's runtime and dependencies;
  - for `rtm` with `require-commits`, the full git history (`fetch-depth: 0` on the checkout);
  - for `mermaid`, Node.js and mermaid-cli, once a design doc has a diagram.
- **Locally:** `uv tool install git+https://github.com/wtlinnertz/pipeline-gates@<tag>`, then
  `pipeline-gates all --require-commits` in a project. Same checks as CI on a pull request,
  except the security scans.
- **Locally, without uv**, whose install and launcher Windows Smart App Control can block: put a
  checkout's `src` folder on `PYTHONPATH`, then `python -P -m pipeline_gates all --require-commits`.
- **Config:** each project's `tools/gates.toml`. `--config <file>` reads another file, and
  `--roots <folder> ...` replaces the spec roots, for example with one OpenSpec change's specs.
- **Dependencies:** no Python packages, only the standard library. `rtm` runs `git`, and
  `mermaid` runs Node with the mermaid-cli in the project's own `node_modules`. `git` and Node
  must be in a PATH folder outside the project; on Windows, as `git.exe` and `node.exe`.
- **Tests:** `python -m pip install ".[test]"`, then `python -m pytest`.

Coverage is read from JUnit XML test results, not from text in test files. A requirement
counts only if a test with its ID in the name or class name ran and passed. Any failing test
with the ID fails it, and with `--require-commits` it also needs a commit with its ID on a
`Refs:` line.

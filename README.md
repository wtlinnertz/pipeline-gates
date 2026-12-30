# pipeline-gates

The gate logic for every project built with the AI dev pipeline. Projects call it from
their thin `pipeline-gates.yml` workflow, pinned to a commit SHA. Fix a gate here once;
Dependabot offers the new SHA to every project.

Only run the gates on a repo you trust. `test` runs the project's own test command and `mermaid`
runs the project's own mermaid-cli, so code from the repo runs with your permissions. A green
result doesn't mean the repo is safe.

- **CI:** `uses: wtlinnertz/pipeline-gates@<sha>` with `gate: lint | test | rtm | mermaid | all`.
  Two optional inputs, both for `rtm`: `require-commits: "true"` makes every requirement need a
  commit, and `out` sets where the matrix is written (default `rtm.md`).
- **What the caller sets up:** Python 3.11+. The action runs from its own folder and installs
  nothing, so also set up:
  - for `test`, the project's runtime and dependencies;
  - for `rtm` on a pull request, or with `require-commits`, the full git history (`fetch-depth: 0` on the checkout);
  - for `mermaid`, Node.js and mermaid-cli, once a design doc has a diagram.
- **Locally:** `uv tool install git+https://github.com/wtlinnertz/pipeline-gates@<tag>`, then
  `pipeline-gates all --require-commits` in a project. Same checks as CI on a pull request,
  except the security scans and the comparison with the base branch (see "Specs stay checked").
- **Locally, without uv**, whose install and launcher Windows Smart App Control can block: put a
  checkout's `src` folder on `PYTHONPATH`, then `python -P -m pipeline_gates all --require-commits`.
- **Config:** each project's `tools/gates.toml`. `--config <file>` reads another file, and
  `--roots <folder> ...` replaces the spec roots, for example with one OpenSpec change's specs.
  A section or key the gates don't know, or a value of the wrong type, stops every gate. A design folder must
  exist, except `docs/designs`.
- **Diagrams:** `mermaid` reads every `.md`, `.markdown` and `.mdx` file under the design folders, and every `.mmd` and `.mermaid`
  file as one whole diagram, all in any letter case. It fails when mermaid-cli refuses a diagram, and also when it passed one
  over, and then gives the line of each diagram in that document. Open a diagram with ```` ```mermaid ```` alone on its line and
  close it with ```` ``` ```` alone on its line. In a quote, directly after a bullet, with tildes or with a title it isn't drawn, so
  it fails. In text, write such an opening in a code span. With no diagram, `mermaid` prints `SKIPPED` and needs no Node.js.
- **Specs stay checked:** on a pull request the action passes `--base refs/remotes/origin/<base branch>`. `rtm` then fails when a
  requirement that the base's spec roots find in the current files is not in this run's roots, or when the base has
  roots and this run has none. It also fails when git can't read that branch or its settings file is damaged. To do
  the same locally, fetch first and add `--base origin/main`. The other gates ignore the option.
- **Specs:** `lint` and `rtm` fail when a spec root holds no `spec.md`, or when they read nothing in one of those files.
  A requirement is a list item that starts with its ID or a `### Requirement:` heading with an ID, and nothing in a fenced code
  block is one. `lint` fails on a mistyped ID such as `REQ-01` or `req 1`, on an ID that a spec names and no spec defines, and
  on a `Requirement:` heading that gave no requirement. It finds IDs in any layout and also in a code block. With
  `--roots`, the IDs in the configured roots count as defined. It also fails on a statement that nobody filled in: a system,
  response or clause that is only a placeholder, or an open `TBD`, `TBC` or `NEEDS CLARIFICATION`.
- **Result files:** before it runs the test command, `test` deletes the JUnit files that match
  `[tests] junit`, tracked ones too. `git restore` brings back only what git has, so other files cannot be
  brought back. It deletes nothing and fails if one of them is outside the repo or behind a link. The command
  must then write a result with at least one test case for every pattern, or `test` names the patterns that have none
  and fails. A skipped test is enough. `test` and
  `rtm` also fail on a matching file that is empty, cut off or can't be read as XML for another reason. `test`
  doesn't delete such a file first, so delete it yourself if it's an old result. Point each pattern at a folder
  that holds only results.
- **Results in another format:** `test` and `rtm` read only JUnit XML and fail on a matching result file of NUnit, xUnit.net,
  TestNG or Visual Studio (TRX), whether its tests passed or not. Make the tool write JUnit XML. If it writes both and
  the JUnit files hold the same tests, narrow the pattern to those, such as `target/surefire-reports/TEST-*.xml` for Maven
  with TestNG. `test` doesn't delete such a file first either. Other XML, such as a coverage report, is left out.
- **Results that fail `test`, also when the command exits 0:** a failed test, an error outside any test, or no
  passed test at all. A Jest `test.todo` stops `test` and `rtm`, because Jest's reporter writes it like a passed test.
  Use `test.skip`. A tool that writes every try of a rerun test, such as `gotestsum --rerun-fails`, fails it too.
- **Dependencies:** no Python packages, only the standard library. `rtm` runs `git`, and
  `mermaid` runs Node with the mermaid-cli in the project's own `node_modules`. `git` and Node
  must be in a PATH folder outside the repo; on Windows, as `git.exe` and `node.exe`.
- **Tests:** `python -m pip install ".[test]"`, then `python -m pytest`.

Coverage is read from JUnit XML test results, not from text in test files. A requirement
counts only if a test with its ID in the name or class name ran and passed. Any failing test
with the ID fails it, and with `--require-commits` it also needs a commit that changes a file and has
its ID on a `Refs:` line. That line holds only full IDs, separated by commas or spaces, and a comma at the end continues
it on the next line. A merge commit is compared with its first parent. An ID in a pytest parameter, as in
`test_REQ_001_x[REQ-002]`, doesn't count for REQ-002. A test marked as skipped, not run, disabled or (in Playwright)
expected to fail doesn't count.
Jest and Vitest leave no mark on a test that is expected to fail, so that one counts as passed. `rtm` counts only result files with the XML root `testsuite` or `testsuites`. On its own it
reads whatever is there, so run `test` first, as `all` does.

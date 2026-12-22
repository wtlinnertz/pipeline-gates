# Tasks

## 1. The helper

- [ ] 1.1 Add tests for `find_program`, named for REQ-SEC-507, that run on Linux and Windows. The test folder is the repo and the current folder; a second temporary folder outside it, last on PATH, holds the real program. Files are named `git.exe` on Windows and `git` elsewhere, and are executable. Every folder that must be skipped holds such a file of its own. For each case below, expect exactly the real program's absolute path, and expect `None` when the real folder is not on PATH. Folder links are symlinks on Linux and junctions on Windows, which need no special rights. Verify they pass after 1.4.
  - A program in the repo root, with `NoDefaultCurrentDirectoryInExePath` set and with it removed.
  - PATH starts with an empty entry, with `.`, or with the repo root's absolute path.
  - A repo subfolder, named on PATH by relative path, by absolute path, and through `..`.
  - A relative entry that leads to a folder outside the repo.
  - A folder outside the repo that is a link to a repo subfolder.
  - A folder in the repo that is a link to a folder outside it.
  - A folder outside the repo that is a link to that link.
  - The current folder is a subfolder of a repo with a `.git` folder, then with a `.git` file, and PATH names a different folder of that repo. Repeat with the current folder reached through a link outside the repo.
- [ ] 1.2 Add REQ-SEC-507 tests for links to the program itself, skipped only if Windows refuses to make a symlink: a program link outside the repo that leads to a file in the repo; one that leads to a link in the repo that leads out again; and one that stays outside the repo, which is accepted and returned as PATH writes it. Verify they pass after 1.4.
- [ ] 1.3 Add REQ-SEC-507 tests for entries that cannot be used, each followed by the real program, which must be returned. Verify they pass after 1.4.
  - A link loop on PATH: `find_program` returns without an error, and gives `None` when the loop is the only entry. Run it once more with the file check faked to accept the looped program, so that the link limit itself is reached.
  - An otherwise good program for which `os.path.realpath` is faked to raise `OSError`, for that program only.
  - A folder with the program's name; on Linux, also a file that is not executable.
  - Windows only: a folder outside the repo with only `git.cmd`, `git.bat`, `git.exe.cmd` or `git`; an entry without a drive that leads to a folder outside the repo with a `git.exe`.
- [ ] 1.4 Add `find_program` in `src/pipeline_gates/programs.py` as `design.md` decides, standard library only. Verify the tests of 1.1 to 1.3 pass.

## 2. The gates

- [ ] 2.1 Change the tests that fake Node's lookup (`Mermaid.render` and `test_REQ_SEC_506_file_names_...`) to fake `mermaid.find_program`. In `test_REQ_SEC_506_a_command_file_...`, move the launcher folders outside the test repo, so that the file type is the only reason to skip them, and add a check that a `node.exe` in such a folder is accepted. Verify all REQ-536, REQ-SEC-501 and REQ-SEC-506 tests pass after 2.4.
- [ ] 2.2 Add a REQ-SEC-507 test for each gate, `rtm` and `mermaid`, through the command line with only `subprocess.run` faked: a program in the repo root and one in a repo subfolder on PATH, and the real one further along. Verify, after 2.4, that each gate exits 0 and starts exactly one command (`mermaid` has one document), whose first item is the real program's absolute path.
- [ ] 2.3 Add a REQ-555 test: with specs and results present, no git on PATH, then PATH not set, then git only in a repo folder on PATH, `rtm` exits 1, starts nothing, and its message has `git not found`, `Install Git` and `PATH`. Add the last case for Node to the REQ-536 tests. Verify they pass after 2.4.
- [ ] 2.4 Use `find_program` for git in `read_git_log` and for Node in `check`, with the messages in `design.md`, and remove `find_node`. Verify the whole suite passes, and that `git grep -nE "shutil|find_node" -- src` finds nothing.
- [ ] 2.5 Add REQ-SEC-508 tests. On every platform: the environment given to `subprocess.run` has `NoDefaultCurrentDirectoryInExePath` and every other variable of the gate's, and `os.environ` is unchanged. Windows only: with a real run and a stand-in renderer that starts a program by name through a shell, a `.cmd` file of that name in the repo root is not started. Verify they pass after 2.6.
- [ ] 2.6 Give the renderer's `subprocess.run` a copy of the environment with the variable set, as `design.md` decides. Verify the tests of 2.5 pass.
- [ ] 2.7 Change the Dependencies item in `README.md` to say that git and Node must be in a PATH folder outside the project. Verify by reading it against REQ-SEC-507.

## 3. Real check on the owner's Windows laptop

In PowerShell, in a new throwaway git repo outside this one. Use `python -P -m pipeline_gates` with
`PYTHONPATH` on this repo's `src`. Nothing from this group is committed here.

- [ ] 3.1 Set up the repo: one commit with `Refs: REQ-001`; `tools/gates.toml` with `[specs] roots = ["specs"]` and `[tests] junit = ["test-results/*.xml"]`; a spec with `- REQ-001: THE system SHALL do A.`; a result file with a passing `test_REQ_001_a`; one design doc with a diagram; and a stand-in `node_modules/@mermaid-js/mermaid-cli` whose `bin.mmdc` script writes `process.execPath` to `node-used.txt` and then starts a program by name through a shell, with a `.cmd` file of that name in the repo root that leaves a marker file. Copy `C:\Windows\System32\whoami.exe` to the repo root as `git.exe` and as `node.exe`. Verify `Get-AuthenticodeSignature` says `Valid` for both.
- [ ] 3.2 In that shell only, remove `NoDefaultCurrentDirectoryInExePath`. Run `rtm --require-commits`. Verify it exits 0 and `rtm.md` has the commit's short SHA, which only the real git can give.
- [ ] 3.3 In the same shell, run `mermaid`. Verify it exits 0, `node-used.txt` has the path of the installed Node, and the marker file is not there.
- [ ] 3.4 Give the owner the output of 3.1 to 3.3, then delete the throwaway folder. Verify `git status` here shows nothing from this group.

## 4. All gates

- [ ] 4.1 Run `python -P -m pipeline_gates lint --roots openspec/changes/tool-lookup/specs`, then `python -P -m pipeline_gates all --require-commits` as `AGENTS.md` says, with the work committed. Verify both exit 0.

## Workflow follow-up

- Commits that carry this work have one line `Refs: REQ-536, REQ-555, REQ-SEC-506, REQ-SEC-507, REQ-SEC-508`.
- The normal gates read `openspec/specs`, so they check REQ-555, REQ-SEC-507 and REQ-SEC-508 only once
  this change is archived. Run `all --require-commits` again after archiving.

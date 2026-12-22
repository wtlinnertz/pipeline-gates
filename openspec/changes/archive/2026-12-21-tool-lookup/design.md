# Design

## Context

See `proposal.md` for why. Two places start an outside program: `read_git_log` in `rtm.py` (git) and
`check` in `mermaid.py` (Node). Both work from the current folder, where `tools/gates.toml` is. The gates
run on Python 3.11 or later, on Windows, Linux and macOS, with the standard library only.

## Goals / Non-Goals

**Goals:** one rule for finding a program, with the same result on every platform and in every shell.

**Non-Goals:** a general replacement for `shutil.which`; settings for where to look; the test command in
`tools/gates.toml`, which runs the project's own code by design.

## Decisions

- **One function, `find_program(name) -> str | None`, in a new `src/pipeline_gates/programs.py`.** Both
  gates import it. It goes in its own file because `rtm.py` and `mermaid.py` do not import each other.
- **It reads PATH itself**, entry by entry, and returns the first program that passes every check below, or
  `None`. The current folder is never searched unless PATH names it, and then it is inside the repo. The
  result does not depend on `NoDefaultCurrentDirectoryInExePath`. A skipped entry does not end the search,
  because the real program can be further along PATH. If PATH is not set, nothing is found.
- **The checks, for each PATH entry:**
  1. The entry is absolute by `Path.is_absolute()`. This skips empty entries, `.` and, on Windows, entries
     without a drive, such as `\tools` or `C:tools`. `os.path.isabs` was rejected: before Python 3.13 it
     accepts `\tools`.
  2. The entry joined with the file name is a file that can be executed. The file name is `<name>.exe` on
     Windows and `<name>` elsewhere. `PATHEXT` is not read.
  3. The way to the program never passes through the repo. The helper walks the path one part at a time and
     follows each link (symlink or junction) with `os.readlink`. If any folder on the way is the repo
     folder, the entry is skipped. The path that `os.path.realpath(..., strict=True)` gives is walked the
     same way, which covers a Windows drive letter made with `subst`.
- **Every step is checked, not only the ends**, because a link stored in the repo is the repo's to change,
  wherever it leads. Checking only the path as written and the resolved path was rejected: it is about 15
  lines shorter, but says nothing about the links in between.
- **Folders are compared with `os.path.samefile`, not as text**, so letter case, short Windows names and
  junctions do not matter. `..` is applied as the system does it: on Windows before links are followed,
  elsewhere after.
- **At most 40 links are followed for one path.** A link loop therefore counts as not found; it cannot hang
  or crash the gate.
- **A candidate that cannot be checked is skipped.** An `OSError` or `ValueError` from any check moves on to
  the next entry. The exception is a path that is not a link, for which `os.readlink` gives `EINVAL`, or on Windows a
  `ValueError` for another kind of reparse point. The walk goes on past it.
  `Path.resolve(strict=True)` is not used, because before Python 3.13 it raises `RuntimeError` for a loop.
- **The repo is the nearest folder that holds `.git`** (a folder, or a file in a worktree or submodule),
  from the current folder up, after its links are resolved, or the current folder if none does. A submodule
  is a repo of its own. The current folder alone was rejected: a project can be a subfolder of its repo. The
  topmost `.git` was rejected: some people keep their home folder in git, and every program installed under
  it would be skipped. Asking git is not possible, because this runs before git is found.
- **It returns the path as PATH writes it, not the resolved one.** Version managers use one link for many
  programs and look at the name they were started by.
- **A git or Node installed inside the repo, such as in `.venv`, is skipped**, even when it is the only
  one. The gate then reports the program as not found. There is no setting to allow it.
- **Messages.** Both say where the gate looks, so a copy inside the repo does not make them confusing.
  - git: `git not found in a PATH folder outside this repo. Install Git, and check that its folder is on
    PATH.` It is a `RuntimeError` from `read_git_log`, which the command line already prints without a
    stack trace, exit 1 (REQ-547).
  - Node: `Node.js not found in a PATH folder outside this repo. Install Node.js 22 (22.13 or later), then
    run 'npm ci'.`
- **The renderer's environment is a copy of the gate's, with `NoDefaultCurrentDirectoryInExePath` set.**
  The copy is passed to `subprocess.run`; `os.environ` is not changed. On Windows `os.environ` upper-cases
  names, so the copy sets the upper-case name there and there is one spelling only. Elsewhere names are case
  sensitive, so it keeps the documented one. Windows reads the variable when a program is started by name,
  both by `cmd.exe` and by Node's own `spawn`. It is set on every platform and has no effect outside
  Windows.
- **REQ-SEC-507 gets its own spec folder, `program-lookup`.** The rule belongs to two gates, so
  `gate-rtm` or `gate-mermaid` would each hide it from the other, and stating it in both would let the two
  drift apart. `cli` is about the command line and `gates-config` about the settings file.
  `requirement-parsing` is the precedent: a rule that several gates share has its own folder. REQ-555 goes
  in `gate-rtm`, because it is what that gate reports, as REQ-536 is in `gate-mermaid`.

## Risks / Trade-offs

- [A project's only git or Node is inside the repo] → The message says where the gate looks.
- [On Windows, git or Node is only a `.cmd` or `.bat` launcher] → Same message. Git for Windows and the
  Node.js installer both provide an `.exe`.
- [Following links by hand is about 20 lines that must be right] → Each kind of link has its own test, and
  the resolved path is checked as well.
- [A program the renderer starts that ignores the variable] → Not covered. The requirement is that the
  gate sets it.
- [Links on a virtual drive that Windows cannot resolve] → The program is skipped and reported as not
  found. Install it on a normal drive.
- [CI runs the tests on Linux only] → Every scenario but the Windows launcher runs there. The Windows-only
  tests and the real check in `tasks.md` run on the owner's laptop.

## Migration Plan

Callers pin a commit SHA. The rule applies from the release that includes this change. To roll back, a
caller pins the earlier SHA again.

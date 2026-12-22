"""Find an outside program (git, Node) that is not part of the repo."""

from __future__ import annotations

import errno
import os
from pathlib import Path

_MAX_LINKS = 40


def find_program(name: str) -> str | None:
    """Absolute path of <name> (<name>.exe on Windows) from the first usable PATH folder, or None.

    Only PATH is read: not the current folder or PATHEXT. A program reached through the repo doesn't count.
    """
    repo = _repo_root()
    file = f"{name}.exe" if os.name == "nt" else name
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not Path(entry).is_absolute():
            continue
        path = os.path.join(entry, file)
        try:
            if (os.path.isfile(path) and os.access(path, os.X_OK) and _avoids(path, repo)
                    # The resolved path too: a Windows `subst` drive is not a link that can be read.
                    and _avoids(os.path.realpath(path, strict=True), repo)):
                return path
        except (OSError, ValueError):
            continue
    return None


def _repo_root() -> Path:
    """The nearest folder from the current one up that holds .git, or else the current folder."""
    here = Path(os.path.realpath(os.getcwd()))
    return next((p for p in (here, *here.parents) if os.path.exists(p / ".git")), here)


def _avoids(path: str, repo: Path) -> bool:
    """False if the way to `path`, followed one link at a time, passes through the repo folder."""
    # Windows applies ".." before it follows links; elsewhere it applies after.
    todo = list(reversed(Path(os.path.normpath(path) if os.name == "nt" else path).parts))
    here = Path(todo.pop())
    links = 0
    while True:
        if os.path.samefile(here, repo):
            return False
        if not todo:
            return True
        part = todo.pop()
        step = here.parent if part == ".." else here / part
        try:
            target = Path(os.readlink(step))
        except (OSError, ValueError) as e:
            # Not a link: EINVAL, or on Windows a ValueError for another kind of reparse point.
            if isinstance(e, OSError) and e.errno != errno.EINVAL:
                raise
            here = step
            continue
        links += 1
        if links > _MAX_LINKS:
            raise OSError(errno.ELOOP, "too many links", path)
        if target.is_absolute():
            here = Path(target.anchor)
            todo += reversed(target.parts[1:])
        else:
            todo += reversed(target.parts)

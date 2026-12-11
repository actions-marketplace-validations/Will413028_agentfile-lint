"""File discovery: git-tracked files by default, or a file-system walk with `--no-git` (docs/adr/0006);
always the full set (never just argv)."""
from __future__ import annotations

import functools
import os
import posixpath
import re
import subprocess
from pathlib import Path

# Personal, usually untracked instruction files: discovered only through a glob that names them
# (`**/CLAUDE.local.md` in the default), never through a wider one such as `**/*.md`.
LOCAL_SUFFIX = ".local.md"
# Directories a `--no-git` walk never enters, at any depth: version-control data and dependency or
# tool caches. A fixed list, not `.gitignore` (docs/adr/0006).
SKIP_DIRS = frozenset({
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__", ".tox", ".mypy_cache",
    ".pytest_cache", ".ruff_cache", ".cache", ".direnv", ".gradle", ".next", ".terraform",
})


class DiscoverError(Exception):
    pass


@functools.lru_cache(maxsize=None)
def glob_to_regex(glob: str, capture: bool = False) -> re.Pattern[str]:
    """`**/` matches zero or more directories, `*` and `?` never cross `/`.

    With `capture`, each `*` run of a path segment becomes a group (used by `{1}` in templates).
    """
    out: list[str] = []
    i = 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("**", i):
            out.append(".*")
            i += 2
        elif glob[i] == "*":
            out.append("([^/]*)" if capture else "[^/]*")
            i += 1
        elif glob[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(glob[i]))
            i += 1
    return re.compile("".join(out) + r"\Z")


def matches(path: str, globs: list[str]) -> bool:
    """A plain glob match (overrides, exclusions); discovery uses `discovered`."""
    return any(glob_to_regex(g).match(path) for g in globs)


@functools.lru_cache(maxsize=None)
def _compile_glob_filter(globs: tuple[str, ...]):
    """Compile `globs` into fast exact/suffix sets and regexes (preserving the `.local.md` rule)."""
    nonlocal_exact: set[str] = set()
    nonlocal_suffixes: set[str] = set()
    nonlocal_wildcards: list[tuple[re.Pattern[str], str]] = []
    local_exact: set[str] = set()
    local_suffixes: set[str] = set()
    local_wildcards: list[tuple[re.Pattern[str], str]] = []

    for g in globs:
        is_local = g.endswith(LOCAL_SUFFIX)
        ex, sf, wc = (local_exact, local_suffixes, local_wildcards) if is_local else (nonlocal_exact, nonlocal_suffixes, nonlocal_wildcards)
        if "*" not in g and "?" not in g:
            ex.add(g)
        elif g.startswith("**/") and "*" not in g[3:] and "?" not in g[3:]:
            lit = g[3:]
            ex.add(lit)
            sf.add("/" + lit)
        else:
            # Extract trailing literal suffix after the last glob wildcard to reject non-matching paths cheaply.
            last_wild = max(g.rfind("*"), g.rfind("?"))
            tail = g[last_wild + 1:]
            wc.append((glob_to_regex(g), tail))

    sf_tuple = tuple(nonlocal_suffixes)
    local_sf_tuple = tuple(local_suffixes)

    def match(path: str) -> bool:
        if path.endswith(LOCAL_SUFFIX):
            if path in local_exact or (local_sf_tuple and path.endswith(local_sf_tuple)):
                return True
            return any((not tail or path.endswith(tail)) and pat.match(path) for pat, tail in local_wildcards)
        if path in nonlocal_exact or (sf_tuple and path.endswith(sf_tuple)):
            return True
        return any((not tail or path.endswith(tail)) and pat.match(path) for pat, tail in nonlocal_wildcards)

    return match


def discovered(path: str, globs: list[str]) -> bool:
    """Whether discovery takes `path`: a glob matches it, and a `.local.md` file only through a glob
    that itself ends in `.local.md`."""
    if not globs:
        return False
    return _compile_glob_filter(tuple(globs))(path)


def repo_root(cwd: Path) -> Path:
    try:
        out = subprocess.run(
            ["git", "-C", str(cwd), "rev-parse", "--show-toplevel"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise DiscoverError("not inside a git repository (or git is not installed)") from exc
    return Path(out)


def tracked_files(root: Path) -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=True, capture_output=True, text=True,
    ).stdout
    return sorted(p for p in out.split("\0") if p)


def walked_files(root: Path) -> list[str]:
    """Every file under `root` outside `SKIP_DIRS`, as sorted POSIX paths. Directory symlinks are not
    followed (no loops, no files outside `root`); file symlinks are listed like tracked ones."""
    def fail(exc: OSError) -> None:  # a partial set would make cross-file checks wrong, not just short
        raise DiscoverError(f"cannot read {exc.filename}: {exc.strerror}") from exc

    out: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root, onerror=fail):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        rel = Path(dirpath).relative_to(root)
        out.extend((rel / name).as_posix() for name in filenames)
    return sorted(out)


def list_files(root: Path, use_git: bool = True) -> list[str]:
    """The file set rules see: `git ls-files`, or the walk for `--no-git`."""
    return tracked_files(root) if use_git else walked_files(root)


def matching_files(root: Path, globs: list[str], files: list[str]) -> list[str]:
    """Files from `files` (`list_files`) matching `globs` that exist in the working tree (staged
    deletions skipped)."""
    if not globs:
        return []
    match = _compile_glob_filter(tuple(globs))
    return [p for p in files if match(p) and (root / p).is_file()]


def aliases(root: Path, paths: list[str]) -> dict[str, str]:
    """Paths that are the same file as another path in the same directory: alias -> kept path.

    `CLAUDE.md -> AGENTS.md` gives one file two names in one directory, each loaded by a different
    agent, so it is analyzed once. Identity is device and inode, so case-insensitive file systems agree
    and a symlink loop is skipped. The kept path is the first non-symlink, else the first in sort order.
    The same file in another directory is a separate load location and is analyzed on its own.
    """
    groups: dict[tuple[str, int, int], list[str]] = {}
    for path in paths:
        try:
            st = os.stat(root / path)
        except OSError:
            continue
        groups.setdefault((posixpath.dirname(path), st.st_dev, st.st_ino), []).append(path)
    out: dict[str, str] = {}
    for members in groups.values():
        kept = next((p for p in members if not (root / p).is_symlink()), members[0])
        out.update({p: kept for p in members if p != kept})
    return out

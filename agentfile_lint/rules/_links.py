"""Shared relative Markdown link verification (used by S14 for skills and D4 for reference docs)."""
from __future__ import annotations

import posixpath
import re
from urllib.parse import unquote

from .. import frontmatter
from ..context import Context
from ..discover import SKIP_DIRS
from ..finding import Finding
from ._text import SPAN, parent_dirs, prose_lines

_TARGET = r"\(\s*<?((?:[^()\s<>]|\([^()\s]*\))+)>?(?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'))?\s*\)"
_LINK = re.compile(r"(?<![!\\])\[[^\]\n]*\]" + _TARGET)
_IMAGE = re.compile(r"!\[[^\]\n]*\]" + _TARGET)
_NOT_A_PATH = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:|[#/]|.*[{}<>$]")


def check_relative_links(ctx: Context, family: str, rule_id: str, *, skip_frontmatter: bool) -> list[Finding]:
    """Verify every relative Markdown link in `family` resolves to a tracked file or directory."""
    found: list[Finding] = []
    for path, text in ctx.family_files.get(family, {}).items():
        body_start = 0
        body = text
        if skip_frontmatter:
            split = frontmatter.split(text)
            body_start = split[1] if split is not None else 0
            body = "\n".join(text.split("\n")[body_start:])
        directory = posixpath.dirname(path)
        for offset, line in prose_lines(body):
            number = offset + body_start
            for m in _LINK.finditer(_IMAGE.sub(" ", SPAN.sub(" ", line))):
                target = unquote(re.split(r"[#?]", m.group(1))[0])
                if not target or _NOT_A_PATH.match(m.group(1)) or ("/" not in target and "." not in target):
                    continue
                resolved = posixpath.normpath(posixpath.join(directory, target))
                if resolved == ".." or resolved.startswith("../"):
                    continue
                if resolved == "." or resolved in ctx.dirs:
                    continue
                if resolved in ctx.tracked_set and (not target.endswith("/") or (ctx.root / resolved).is_dir()):
                    continue
                if any(d in ctx.tracked_set for d in parent_dirs(resolved + "/x")) or SKIP_DIRS & set(resolved.split("/")):
                    continue
                found.append(Finding(
                    path, number, rule_id,
                    f"link target `{target}` is not a tracked file or directory "
                    f"(looked for {resolved}); an agent that follows the link finds nothing",
                ))
    return found

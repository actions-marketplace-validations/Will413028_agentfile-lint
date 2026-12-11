"""D1 to D4: size, line-length, and link checks for reference documents (docs/rules.md, "D1 to D4 reference docs").

Runs on the docs file family (`[discover] docs_globs`, empty by default so repositories opt in).
"""
from __future__ import annotations

from typing import Any

from ..context import Context
from ..discover import glob_to_regex
from ..errors import check_keys, expect_int, expect_str, expect_table_list, require_keys
from ..finding import Finding
from ._links import check_relative_links
from ._text import split_lines

FAMILY = "docs"

CHECKS = (
    ("D1", "doc-bytes", "bytes per reference doc file (max_bytes)"),
    ("D2", "doc-lines", "lines per reference doc file (max_lines)"),
    ("D3", "doc-line-chars", "characters per line in a reference doc file (max_chars)"),
    ("D4", "doc-links", "a relative Markdown link in a reference doc points to a tracked file or directory"),
)
WHOLE_FILE = ("D1", "D2")

_LIMIT_KEYS = (("D1", "max_bytes"), ("D2", "max_lines"), ("D3", "max_chars"))


def validate(shared: Any, tables: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    params: dict[str, Any] = {}
    effective: dict[str, dict[str, Any]] = {}
    for rule_id, key in _LIMIT_KEYS:
        where = f"rules.{rule_id}"
        table = tables[rule_id]
        check_keys(table, {"level", key, "limits"}, where)
        require_keys(table, [key], where)
        limit = expect_int(table[key], f"{where}.{key}")
        limits = []
        for i, raw in enumerate(expect_table_list(table.get("limits", []), f"{where}.limits")):
            at = f"{where}.limits[{i}]"
            check_keys(raw, {"glob", key}, at)
            require_keys(raw, ["glob", key], at)
            limits.append({"glob": expect_str(raw["glob"], f"{at}.glob"), key: expect_int(raw[key], f"{at}.{key}")})
        params[rule_id] = {"default": limit, "limits": limits, "key": key}
        effective[rule_id] = {key: limit, "limits": limits}
    d4 = tables["D4"]
    check_keys(d4, {"level"}, "rules.D4")
    effective["D4"] = {"level": d4["level"]}
    return params, effective


def _limit_for(path: str, cfg: dict[str, Any]) -> int:
    key = cfg["key"]
    for entry in cfg["limits"]:
        if glob_to_regex(entry["glob"]).match(path):
            return entry[key]
    return cfg["default"]


def check(path: str, text: str, params: dict[str, Any], levels: dict[str, str]) -> list[Finding]:
    found: list[Finding] = []
    if levels["D1"] != "off":
        limit = _limit_for(path, params["D1"])
        size = len(text.encode("utf-8"))
        if size > limit:
            found.append(Finding(path, 0, "D1", f"file is {size} bytes, limit {limit}"))
    lines = split_lines(text)
    if levels["D2"] != "off":
        limit = _limit_for(path, params["D2"])
        if len(lines) > limit:
            found.append(Finding(path, 0, "D2", f"file has {len(lines)} lines, limit {limit}"))
    if levels["D3"] != "off":
        limit = _limit_for(path, params["D3"])
        for lineno, line in enumerate(lines, 1):
            if len(line) > limit:
                found.append(Finding(path, lineno, "D3", f"line is {len(line)} characters, limit {limit}"))
    return found


def check_repo(ctx: Context, params: dict[str, Any], levels: dict[str, str]) -> list[Finding]:
    if levels["D4"] == "off":
        return []
    return check_relative_links(ctx, FAMILY, "D4", skip_frontmatter=False)

"""R3a: a test name written in backticks must be defined somewhere in the repository.

Per language, `test_defs` gives the shape of a name, how its definition looks and which tracked
files to search. A language with no matching tracked file is skipped (nothing to judge against).
"""
from __future__ import annotations

import re
from typing import Any

from ..context import Context
from ..discover import glob_to_regex
from ..errors import check_keys, expect_regex, expect_str, expect_str_list, expect_table_list, require_keys, ConfigError
from ..finding import Finding
from ._text import code_spans, prose_lines

ID = "R3a"
NAME = "test-names"
DESCRIPTION = "test names referenced in backticks exist in the repository"
CHECKS = ((ID, NAME, DESCRIPTION),)


def validate(shared: None, tables: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    params = _params(tables)
    return params, {ID: params}


def _params(tables: dict[str, dict[str, Any]]) -> dict[str, Any]:
    params = tables[ID]
    where = f"rules.{ID}"
    check_keys(params, {"level", "test_defs"}, where)
    require_keys(params, ["test_defs"], where)
    defs = []
    for i, raw in enumerate(expect_table_list(params["test_defs"], f"{where}.test_defs")):
        at = f"{where}.test_defs[{i}]"
        check_keys(raw, {"name", "definition", "files"}, at)
        require_keys(raw, ["name", "definition", "files"], at)
        definition = expect_str(raw["definition"], f"{at}.definition")
        if "{name}" not in definition:
            raise ConfigError(f"{at}.definition: must contain the {{name}} placeholder")
        expect_regex(definition.replace("{name}", "x"), f"{at}.definition")
        defs.append({
            "name": expect_regex(raw["name"], f"{at}.name"),
            "definition": definition,
            "files": expect_str_list(raw["files"], f"{at}.files"),
        })
    return {"level": params["level"], "test_defs": defs}


def _defined_for(ctx: Context, spec: dict[str, Any], candidates: set[str]) -> set[str] | None:
    globs = [glob_to_regex(g) for g in spec["files"]]
    files = [p for p in ctx.tracked if any(g.match(p) for g in globs)]
    if not files:
        return None
    regex = re.compile(spec["definition"].replace("{name}", "(?P<name>" + spec["name"] + ")"), re.MULTILINE)
    missing = set(candidates)
    names: set[str] = set()
    for path in files:
        text = ctx.read(path)
        if text is None or not any(tok in text for tok in missing):
            continue
        for m in regex.finditer(text):
            name = m.group("name")
            names.add(name)
            missing.discard(name)
        if not missing:
            break
    return names


def check_repo(ctx: Context, params: dict[str, Any], levels: dict[str, str]) -> list[Finding]:
    compiled = [(spec, re.compile(spec["name"])) for spec in params["test_defs"]]
    candidates: list[set[str]] = [set() for _ in compiled]
    mentions: list[tuple[str, int, str, list[int]]] = []
    for path, text in ctx.files.items():
        for number, line in prose_lines(text):
            for span in code_spans(line):
                token = span[:-2] if span.endswith("()") else span
                matched_indices = [i for i, (_, shape) in enumerate(compiled) if shape.fullmatch(token)]
                if matched_indices:
                    mentions.append((path, number, token, matched_indices))
                    for i in matched_indices:
                        candidates[i].add(token)
    if not mentions:
        return []
    defined: list[set[str] | None] = [
        _defined_for(ctx, spec, candidates[i]) if candidates[i] else None
        for i, (spec, _) in enumerate(compiled)
    ]
    found: list[Finding] = []
    for path, number, token, matched_indices in mentions:
        active_names = [defined[i] for i in matched_indices if defined[i] is not None]
        if active_names and not any(token in names for names in active_names):
            found.append(Finding(path, number, ID, f"test `{token}` is not defined in any searched test file"))
    return found

"""R4a: dates and issue numbers are state, not rules (docs/adr/0005).

File names that carry a date (a decision record, a plan) are not dates: an R4a match inside a token that
matches `ignore_token_patterns` (by default a token with `/`, a file extension or a date-prefixed slug)
is skipped.
"""
from __future__ import annotations

import re
from typing import Any

from ..errors import check_keys, expect_regex_list, require_keys
from ..finding import Finding
from ._text import prose_lines

CHECKS = (
    ("R4a", "dated-refs", "dates and issue numbers"),
)
_KEYS = {"R4a": {"date_patterns", "issue_patterns", "ignore_token_patterns"}}
_REMOVED = {
    "narrative_level": "removed in 0.7.0 when narrative words became R4b, which 0.12.0 removed; delete this key (docs/adr/0010)",
    "narrative_words": "removed in 0.12.0 with R4b; delete this key (docs/adr/0010)",
}


def validate(shared: None, tables: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    for rule_id, keys in _KEYS.items():
        where = f"rules.{rule_id}"
        check_keys(tables[rule_id], keys | {"level"}, where, _REMOVED)
        require_keys(tables[rule_id], sorted(keys), where)
    a = tables["R4a"]
    params = {
        "date_patterns": expect_regex_list(a["date_patterns"], "rules.R4a.date_patterns"),
        "issue_patterns": expect_regex_list(a["issue_patterns"], "rules.R4a.issue_patterns"),
        "ignore_token_patterns": expect_regex_list(a["ignore_token_patterns"], "rules.R4a.ignore_token_patterns"),
    }
    effective = {rule_id: {key: params[key] for key in sorted(keys)} for rule_id, keys in _KEYS.items()}
    return params, effective


def _token(line: str, start: int, end: int) -> str:
    """The whitespace/backtick-delimited token around a match."""
    left = max(line.rfind(c, 0, start) for c in " \t`") + 1
    cuts = [i for i in (line.find(c, end) for c in " \t`") if i >= 0]
    return line[left:min(cuts) if cuts else len(line)]


def check(path: str, text: str, params: dict[str, Any], levels: dict[str, str]) -> list[Finding]:
    found: list[Finding] = []
    dates = [re.compile(p) for p in params["date_patterns"]] if levels["R4a"] != "off" else []
    issues = [re.compile(p) for p in params["issue_patterns"]] if levels["R4a"] != "off" else []
    ignore = [re.compile(p) for p in params["ignore_token_patterns"]]
    for number, line in prose_lines(text):
        for kind, patterns in (("date", dates), ("issue reference", issues)):
            for pattern in patterns:
                for m in pattern.finditer(line):
                    token = _token(line, m.start(), m.end())
                    if any(i.search(token) for i in ignore):
                        continue
                    found.append(Finding(path, number, "R4a", f"{kind} {m.group(0)!r} goes stale; state the rule, not the moment"))
    return list(dict.fromkeys(found))

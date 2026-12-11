"""G1 to G3: Antigravity hooks.json checks (docs/rules.md, "G1 to G3 Antigravity hooks").

Runs on the agy_hooks file family (`[discover] agy_hooks_globs`, default `.agents/hooks.json`, etc.).
"""
from __future__ import annotations

from typing import Any

from ..errors import levels_only
from ..finding import Finding
from ._json import blank, kind, load

FAMILY = "agy_hooks"

CHECKS = (
    ("G1", "agy-hooks-json", "Antigravity hooks.json is valid JSON and an object"),
    ("G2", "agy-hooks-events", "each hook entry uses only documented Antigravity events and enabled"),
    ("G3", "agy-hooks-handlers", "Antigravity hook handlers match their event structure and have a non-empty command"),
)
WHOLE_FILE = ("G1", "G2", "G3")

FLAT_EVENTS = frozenset({"SessionStart", "PreInvocation", "PostInvocation", "Stop"})
GROUPED_EVENTS = frozenset({"PreToolUse", "PostToolUse"})
_HOOK_KEYS = frozenset({"enabled"}) | FLAT_EVENTS | GROUPED_EVENTS


def validate(shared: None, tables: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    return {}, levels_only(tables)


def check(path: str, text: str, params: dict[str, Any], levels: dict[str, str]) -> list[Finding]:
    if blank(text):
        return []
    data, problem = load(text)
    if problem is not None:
        line = problem.line if problem.invalid else 0
        msg = f"not valid JSON: {problem.why}" if problem.invalid else problem.why
        return [Finding(path, line, "G1", msg)]
    if not isinstance(data, dict):
        return [Finding(path, 0, "G1", f"the file is a JSON {kind(data)}, not an object")]
    found: list[Finding] = []
    for name, entry in data.items():
        if not isinstance(entry, dict):
            found.append(Finding(path, 0, "G2", f"{name} is a JSON {kind(entry)}, not an object"))
            continue
        if "enabled" in entry and not isinstance(entry["enabled"], bool):
            found.append(Finding(path, 0, "G2", f"{name}.enabled must be a boolean"))
        for key, value in entry.items():
            if key not in _HOOK_KEYS:
                found.append(Finding(path, 0, "G2", f"{name}.{key} is not a documented Antigravity hook key"))
                continue
            if key in FLAT_EVENTS:
                found.extend(_check_flat(path, f"{name}.{key}", value))
            elif key in GROUPED_EVENTS:
                found.extend(_check_grouped(path, f"{name}.{key}", value))
    return found


def _check_flat(path: str, where: str, handlers: Any) -> list[Finding]:
    if not isinstance(handlers, list):
        return [Finding(path, 0, "G3", f"{where} must be a list of handler objects")]
    found: list[Finding] = []
    for i, handler in enumerate(handlers):
        found.extend(_check_handler(path, f"{where}[{i}]", handler))
    return found


def _check_grouped(path: str, where: str, groups: Any) -> list[Finding]:
    if not isinstance(groups, list):
        return [Finding(path, 0, "G3", f"{where} must be a list of matcher group objects")]
    found: list[Finding] = []
    for i, group in enumerate(groups):
        at = f"{where}[{i}]"
        if not isinstance(group, dict):
            found.append(Finding(path, 0, "G3", f"{at} must be an object"))
            continue
        if "matcher" in group and not isinstance(group["matcher"], str):
            found.append(Finding(path, 0, "G3", f"{at}.matcher must be a string"))
        handlers = group.get("hooks")
        if not isinstance(handlers, list):
            found.append(Finding(path, 0, "G3", f"{at}.hooks must be a list of handler objects"))
            continue
        for j, handler in enumerate(handlers):
            found.extend(_check_handler(path, f"{at}.hooks[{j}]", handler))
    return found


def _check_handler(path: str, where: str, handler: Any) -> list[Finding]:
    if not isinstance(handler, dict):
        return [Finding(path, 0, "G3", f"{where} must be an object")]
    found: list[Finding] = []
    hook_type = handler.get("type", "command")
    if not isinstance(hook_type, str) or hook_type not in ("command", "prompt"):
        found.append(Finding(path, 0, "G3", f"{where}.type must be 'command' or 'prompt'"))
    elif hook_type == "command":
        cmd = handler.get("command")
        if not isinstance(cmd, str) or not cmd.strip():
            found.append(Finding(path, 0, "G3", f"{where}.command must be a non-empty string"))
    else:
        prompt = handler.get("prompt")
        if not isinstance(prompt, str) or not prompt:
            found.append(Finding(path, 0, "G3", f"{where}.prompt must be a non-empty string"))
    if "timeout" in handler and (isinstance(handler["timeout"], bool) or not isinstance(handler["timeout"], (int, float)) or handler["timeout"] <= 0):
        found.append(Finding(path, 0, "G3", f"{where}.timeout must be a positive number"))
    return found

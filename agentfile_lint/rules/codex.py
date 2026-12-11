"""X1 to X4: Codex config.toml checks (docs/rules.md, "X1 to X4 Codex config").

Runs on the codex file family (`[discover] codex_globs`, default `**/.codex/config.toml`).
"""
from __future__ import annotations

import tomllib
from typing import Any

from ..errors import levels_only
from ..finding import Finding

FAMILY = "codex"

CHECKS = (
    ("X1", "codex-toml", ".codex/config.toml is valid TOML"),
    ("X2", "codex-project-doc", "project_doc_max_bytes and project_doc_fallback_filenames have valid types"),
    ("X3", "codex-mcp-servers", "each mcp_servers entry is a table with command or url"),
    ("X4", "codex-skills", "skills config entries have valid shape"),
)
WHOLE_FILE = ("X1", "X2", "X3", "X4")


def validate(shared: None, tables: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    return {}, levels_only(tables)


def check(path: str, text: str, params: dict[str, Any], levels: dict[str, str]) -> list[Finding]:
    if not text.strip():
        return []
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return [Finding(path, 0, "X1", f"not valid TOML: {exc}; Codex cannot load this configuration")]
    found: list[Finding] = []
    if levels["X2"] != "off":
        found.extend(_check_project_doc(path, data))
    if levels["X3"] != "off":
        found.extend(_check_mcp_servers(path, data))
    if levels["X4"] != "off":
        found.extend(_check_skills(path, data))
    return found


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_pos_int(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, int) and value >= 1


def _check_project_doc(path: str, data: dict[str, Any]) -> list[Finding]:
    found: list[Finding] = []
    if "project_doc_max_bytes" in data and not _is_pos_int(data["project_doc_max_bytes"]):
        found.append(Finding(path, 0, "X2", "project_doc_max_bytes must be a positive integer"))
    if "project_doc_fallback_filenames" in data:
        names = data["project_doc_fallback_filenames"]
        if not isinstance(names, list) or not all(_is_nonempty_str(n) for n in names):
            found.append(Finding(path, 0, "X2", "project_doc_fallback_filenames must be a list of non-empty strings"))
    return found


def _check_mcp_servers(path: str, data: dict[str, Any]) -> list[Finding]:
    if "mcp_servers" not in data:
        return []
    servers = data["mcp_servers"]
    if not isinstance(servers, dict):
        return [Finding(path, 0, "X3", "mcp_servers must be a table of named server entries")]
    found: list[Finding] = []
    for name, entry in servers.items():
        where = f"mcp_servers.{name}"
        if not isinstance(entry, dict):
            found.append(Finding(path, 0, "X3", f"{where} must be a table"))
            continue
        has_cmd = _is_nonempty_str(entry.get("command"))
        has_url = _is_nonempty_str(entry.get("url"))
        if not (has_cmd or has_url):
            found.append(Finding(path, 0, "X3", f"{where} must set a non-empty command or url"))
        if "args" in entry and (
            not isinstance(entry["args"], list) or not all(isinstance(a, str) for a in entry["args"])
        ):
            found.append(Finding(path, 0, "X3", f"{where}.args must be a list of strings"))
        if "env" in entry and not isinstance(entry["env"], dict):
            found.append(Finding(path, 0, "X3", f"{where}.env must be a table"))
    return found


def _check_skills(path: str, data: dict[str, Any]) -> list[Finding]:
    if "skills" not in data:
        return []
    skills = data["skills"]
    if not isinstance(skills, dict):
        return [Finding(path, 0, "X4", "skills must be a table")]
    found: list[Finding] = []
    if "bundled" in skills:
        bundled = skills["bundled"]
        if not isinstance(bundled, dict) or (
            "enabled" in bundled and not isinstance(bundled["enabled"], bool)
        ):
            found.append(Finding(path, 0, "X4", "skills.bundled must be a table with optional boolean enabled"))
    if "config" in skills:
        entries = skills["config"]
        if not isinstance(entries, list):
            found.append(Finding(path, 0, "X4", "skills.config must be an array of tables"))
        else:
            for i, entry in enumerate(entries):
                where = f"skills.config[{i}]"
                if not isinstance(entry, dict):
                    found.append(Finding(path, 0, "X4", f"{where} must be a table"))
                    continue
                if not isinstance(entry.get("enabled"), bool):
                    found.append(Finding(path, 0, "X4", f"{where}.enabled must be a boolean"))
                if "path" in entry and not isinstance(entry["path"], str):
                    found.append(Finding(path, 0, "X4", f"{where}.path must be a string"))
    return found

"""G4 and G5: Antigravity mcp_config.json checks (docs/rules.md, "G4 and G5 Antigravity MCP").

Runs on the agy_mcp file family (`[discover] agy_mcp_globs`).
"""
from __future__ import annotations

from typing import Any

from ..errors import levels_only
from ..finding import Finding
from ._json import blank, kind, load

FAMILY = "agy_mcp"

CHECKS = (
    ("G4", "agy-mcp-json", "Antigravity mcp_config.json is valid JSON with an mcpServers object"),
    ("G5", "agy-mcp-servers", "each Antigravity mcpServers entry has command or url/serverUrl"),
)
WHOLE_FILE = ("G4", "G5")


def validate(shared: None, tables: dict[str, dict[str, Any]]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    return {}, levels_only(tables)


def check(path: str, text: str, params: dict[str, Any], levels: dict[str, str]) -> list[Finding]:
    if blank(text):
        return []
    data, problem = load(text)
    if problem is not None:
        line = problem.line if problem.invalid else 0
        msg = f"not valid JSON: {problem.why}" if problem.invalid else problem.why
        return [Finding(path, line, "G4", msg)]
    if not isinstance(data, dict):
        return [Finding(path, 0, "G4", f"the file is a JSON {kind(data)}, not an object")]
    servers = data.get("mcpServers")
    if not isinstance(servers, dict):
        got = f"mcpServers is a JSON {kind(servers)}" if "mcpServers" in data else "no mcpServers object"
        return [Finding(path, 0, "G4", f"{got}; Antigravity loads no server from this file")]
    found: list[Finding] = []
    for name, entry in servers.items():
        where = f"mcpServers.{name}"
        if not isinstance(entry, dict):
            found.append(Finding(path, 0, "G5", f"{where} must be an object"))
            continue
        cmd = entry.get("command")
        url = entry.get("url")
        srv_url = entry.get("serverUrl")
        has_cmd = isinstance(cmd, str) and bool(cmd.strip())
        has_url = isinstance(url, str) and bool(url.strip())
        has_srv = isinstance(srv_url, str) and bool(srv_url.strip())
        if not (has_cmd or has_url or has_srv):
            found.append(Finding(path, 0, "G5", f"{where} must set a non-empty command, url, or serverUrl"))
        if "args" in entry and (
            not isinstance(entry["args"], list) or not all(isinstance(a, str) for a in entry["args"])
        ):
            found.append(Finding(path, 0, "G5", f"{where}.args must be a list of strings"))
        if "env" in entry and not isinstance(entry["env"], dict):
            found.append(Finding(path, 0, "G5", f"{where}.env must be an object"))
    return found

"""Rule registry. A rule module may report several rule ids from one computation (docs/adr/0005).

Each module exposes:
- `CHECKS`: ((id, name, description), ...), one entry per rule id it reports. Every id has its own
  level; a finding carries the id of the check that produced it.
- `WHOLE_FILE` (optional): ids whose findings are about a whole file or its frontmatter; per-line
  directives reject them.
- `SHARED` (optional): (group, keys), the `[shared.<group>]` table its ids share.
- `FAMILY` (optional, default "instruction"): the file family `check` runs on, one of `FAMILIES`.
  Instruction files are `[discover] globs`; every other family is `[discover] <family>_globs`
  (docs/design.md, File families).
- `validate(shared, tables)`: `shared` is the validated-for-keys `[shared.<group>]` table (or None),
  `tables` maps each of its ids to its `[rules.<id>]` table; returns (params, effective): the module's
  params and, for each of its ids, its effective `[rules.<id>]` table (defaults filled in; `level`
  is set from the merged table), which `Config.rules` and `config --format json` show.
- `check(path, text, params, levels)` (one file, newlines normalized) and/or
  `check_repo(ctx, params, levels)` (the whole tracked set; a module of another family finds its
  files in `ctx.family_files`); `levels` maps each of its ids to its level.
  The engine runs a module once unless all its ids are off and drops findings of an id that is off.
Rules read parameters only; repo-specific behaviour is configuration, never a branch in code.
"""
from __future__ import annotations

from . import agents, agy_hooks, agy_mcp, claude_md, codex, docs, duplicate, hooks, mcp, paths, rot, rule_files, shape, size, skill, specrefs, testnames

MODULES = (size, shape, testnames, paths, specrefs, rot, duplicate, claude_md, rule_files, skill, agents, hooks, mcp, docs, codex, agy_hooks, agy_mcp)

# rule id -> its module, in report order.
RULES = {rule_id: module for module in MODULES for rule_id, _, _ in module.CHECKS}
NAMES = {rule_id: name for module in MODULES for rule_id, name, _ in module.CHECKS}
DESCRIPTIONS = {rule_id: desc for module in MODULES for rule_id, _, desc in module.CHECKS}

# Each check's name is an alias for its id in config files (docs/adr/0004).
ALIASES = {name: rule_id for rule_id, name in NAMES.items()}
if len(ALIASES) != len(RULES) or set(ALIASES) & set(RULES):
    raise RuntimeError("rule names must be unique and must not equal a rule id")

INSTRUCTION = "instruction"
# Every file family, in discovery order: instruction files, SKILL.md, subagent files, hooks settings, .mcp.json.
FAMILIES = (INSTRUCTION, "skill", "agents", "hooks", "mcp", "docs", "codex", "agy_hooks", "agy_mcp")
# File family -> what its files are, for messages.
FAMILY_FILES = {
    INSTRUCTION: "instruction files", "skill": "SKILL.md files", "agents": "subagent files",
    "hooks": "Claude Code settings files",
    "mcp": ".mcp.json files",
    "docs": "reference doc files",
    "codex": "Codex config files",
    "agy_hooks": "Antigravity hooks.json files",
    "agy_mcp": "Antigravity mcp_config.json files",
}
# rule module -> the file family it checks.
FAMILY = {module: getattr(module, "FAMILY", INSTRUCTION) for module in MODULES}
if not set(FAMILY.values()) <= set(FAMILIES):
    raise RuntimeError("a rule module names a file family that FAMILIES does not list")

# `[shared.<group>]` -> its allowed keys.
SHARED = {module.SHARED[0]: set(module.SHARED[1]) for module in MODULES if hasattr(module, "SHARED")}

# Ids and aliases split in 0.7.0 (docs/adr/0005): a configuration error naming the new ids, never an
# alias for the group. Migration aid like the removed-key hints in the rule modules; remove both at 1.0.
_SPLIT = {"R1": ("size", ("R1a", "R1b", "R1c", "R1d")), "R4": ("rot", ("R4a",)), "R5": ("duplicates", ("R5a",))}
RETIRED = {
    key: f"{old} ({alias}) was split in 0.7.0 into "
    + ", ".join(f"{i} ({NAMES[i]})" for i in new)
    + ("; R4b (narrative-words) was removed in 0.12.0 (docs/adr/0010)" if old == "R4" else "")
    + ("; R5b (sibling-duplicates) was removed in 0.15.0 (docs/adr/0011)" if old == "R5" else "")
    + "; name the one you mean (docs/adr/0005)"
    for old, (alias, new) in _SPLIT.items()
    for key in (old, alias)
}
RETIRED.update({
    key: "R4b (narrative-words) was removed in 0.12.0: a word list cannot tell history from a current rule; "
    "delete this table or entry (docs/adr/0010)"
    for key in ("R4b", "narrative-words")
})
RETIRED.update({
    key: "R5b (sibling-duplicates) was removed in 0.15.0: sibling files are not loaded together; "
    "delete this table or entry (docs/adr/0011)"
    for key in ("R5b", "sibling-duplicates")
})
RETIRED.update({
    key: "R6 (constants) was removed in 0.15.0: heuristic pattern match had high false-positive rate and could never block; "
    "delete this table or entry (docs/adr/0011)"
    for key in ("R6", "constants")
})
if set(RETIRED) & (set(RULES) | set(ALIASES)):
    raise RuntimeError("a retired rule id or alias is in use again")

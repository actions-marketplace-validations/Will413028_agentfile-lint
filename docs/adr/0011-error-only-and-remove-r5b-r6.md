# ADR 0011: Error-only levels and removal of R5b and R6

Status: accepted. Implemented in 0.15.0. Amends ADR 0003, ADR 0004, ADR 0005, and ADR 0010.

## Context

Two issues made findings noisy in real repositories:

1. **Warnings were ignored in practice.** Rules shipped at `warn` (and `allowlist` / `disable`
   notes emitted as warnings) did not fail CI unless a repository remembered to pass `--warn-as-error`
   or raise every rule manually. Dozens of warnings accumulated across repositories and hid real
   new problems.
2. **Heuristic rules `R5b` and `R6` produced noise without preventing real bugs.** Sibling
   files (`R5b`) are not loaded together in one agent session (ancestor repetition in one session is
   already covered by `R5a`). `R6` (`constants`) had a 76% false-positive rate in `docs/rules.md` and
   was hardcoded `WARN_ONLY`, so it could never fail CI. Meanwhile, `R3b` (`path-refs`) caught real
   deleted/miswritten paths once project-specific non-path tokens were excluded with
   `ignore_patterns`.

## Decision

1. **Error-only severity (`error` or `off`).** Remove `warn` from `LEVELS`, remove `--warn-as-error`,
   `allowlist.warn_days`, and `WARN_ONLY`. Every enabled rule, allowlist problem, stale override, and
   unused directive emits `"error"` and exits `1`. Passing `"warn"` in configuration fails validation
   (exit `2`) with a message naming `0.15.0`.
2. **Retire `R5b` (`sibling-duplicates`) and `R6` (`constants`).** Remove them from the rule
   registry and presets, matching the retired-id error pattern of ADR 0010 (`R4b`). Keep `R3b`
   (`path-refs`) at `off` in `preset:default` and `error` in `preset:strict`.
3. **Document `docs` family (`D1`–`D4`) and multi-harness configs.** Standardize `docs` checks with
   `D4` (`doc-links`) and per-glob `limits`, and add checks for Codex (`.codex/config.toml` `X1`–`X4`,
   `AGENTS.override.md`) and Antigravity (`GEMINI.md`, `.agents/rules/*.md` 24 KB limit, `hooks.json`
   `G1`–`G3`, `mcp_config.json` `G4`–`G5`).

## Consequences

- Clean runs exit `0` with zero findings; any active problem exits `1`.
- Heuristic rules (`R3b`, `R4a`) and conventions (`C1`, `S5`–`S11`, `S13`) remain `off` by default
  so repositories opt in (or extend `preset:strict` / `preset:agentskills`) and tune exclusions before
  enforcing them as `error`.
- Removing `warn`, `--warn-as-error`, `allowlist.warn_days`, `R5b`, and `R6` is listed under
  `Changed (breaking)` in `CHANGELOG.md`.

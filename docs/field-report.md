# Field report: 22 public repositories with no config

What `agentfile-lint` reports on popular public repositories when nobody configured it, how that
changed from 0.4.0 to 0.5.0, and what the findings that were real looked like. Measured 2026-11-03 with
the releases from PyPI. Per-rule reasons and false-positive rates are in `docs/rules.md`.

0.6.0 was rerun on the same 22 commits on 2026-11-04 (`--format json`, with no config and with
`preset:strict`): every finding (file, line, rule, level) and every exit code is identical to 0.5.0.
0.5.0 was rerun alongside it and reproduced the 2026-11-03 totals exactly. 0.7.0 was rerun on
2026-11-05 the same way: every finding keeps its file, line and level and every exit code is the same
as 0.6.0; only the rule ids changed, since 0.7.0 gives each check its own id (`docs/adr/0005`). 0.8.0
was rerun the same way against 0.7.0: every finding and exit code is identical, including R1b (no
sample file contains the line breaks 0.8.0 stopped counting). The numbers below hold for 0.5.0 to 0.8.0
and use the 0.7.0 ids.

0.9.0 was rerun on 2026-11-06 against 0.8.0 on the same commits (checkouts holding every instruction,
`SKILL.md`, `.claude/` and `.mcp.json` file; both versions on the same checkouts). With no config,
every R and C finding and every exit code is identical (103 findings). With `preset:strict`, they are
identical except 13 new findings on two `.claude/rules/` files in one repository, which the default
globs now include (R5a 12, R6 1). The new families with no config: S1 on 1 `SKILL.md` (1 repository)
and S2 on 199 (8 repositories); no S3, S4, S12, H, M or R1e finding. `preset:agentskills` adds S5 on
4 files (2 repositories), S7 on 30 (2), S8 on 29 (1), S10 on 3 (1) and S11 on 877 (12): keys and names
Claude Code accepts and claude.ai upload rejects. No new finding is an error, so no exit code changes.

## Summary

- 0.5.0 with no config: 103 findings in 11 of 22 repositories; 6 repositories exit 1. 0.4.0 gave 1096
  findings in 19 and failed 12.
- Every 0.5.0 error is the same fact: the `AGENTS.md` files on one path add up to more than 32 KiB, the
  point where Codex stops reading (16 errors in 6 repositories). Only 2 of those files are over the
  limit on their own.
- The other 0.5.0 findings are 20 files over 200 lines and 67 lines repeated between a file and its
  same-name ancestor. In the held-out sample, 0 of 13 repeated lines were false positives.
- The heuristic rules (R3b, R4a, R4b, R6, C1 and R5b across names) were wrong 76% to 100% of the time on the
  tuning sample, so 0.5.0 runs them only with `preset:strict`.

## Sample

- Candidates: `gh search repos "stars:>5000" --sort stars -L 200`, run 2026-11-03, in star order; a
  repository qualifies when it has an `AGENTS.md` or `CLAUDE.md` at its root (95 of 200 did).
- The first 12 are the tuning sample: rules and defaults were adjusted while looking at them. The next 10
  are the held-out sample: used only to measure, after the defaults were fixed (`docs/adr/0003`).
- Each repository was cloned with `--depth 1` at a recorded commit and checked from its root with
  `python -I -m agentfile_lint` and no config file. They hold 1 to 37 tracked `AGENTS.md`/`CLAUDE.md`
  paths each (210 in all, symlinks included).
- Repositories are not named here. Not following this tool's conventions is not a fault, and a few
  thousand stars do not make a repository a test fixture. The commits are recorded privately so the
  numbers can be re-run.

## Findings by version

All 22 repositories, no config:

| | repos exit 1 | repos with findings | R1c error | R1b warn | R5a | R5b | R3b | R4a | R4b | R6 | C1 | total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.4.0 | 12 | 19 | 339 (R1) | 0 | 278 (R5) | | 225 | 160 (R4) | | 40 | 54 | 1096 |
| 0.5.0 to 0.8.0 | 6 | 11 | 16 | 20 | 67 | off | off | off | off | off | off | 103 |
| 0.5.0 to 0.8.0 `preset:strict` | 6 | 19 | 16 | 20 | 87 | 87 | 222 | 108 | 51 | 40 | 50 | 681 |

0.4.0 had one id for each of R1, R4 and R5 and was not rerun per check: its counts for each group
are in the first column of the group. In 0.4.0 every R1 check (bytes per file, lines, line length)
was an `error`.

What changed, by cause:

- **R1, 339 errors to 16.** 0.4.0 failed a file over 12,000 bytes at the root or 6,000 bytes in a
  subdirectory, over 200 lines, or with a line over 500 characters, all at `error`; no agent documents
  the byte or character limits. 0.5.0 makes the error the combined size along a path, which Codex
  documents (32 KiB, `project_doc_max_bytes`), and keeps Claude Code's 200 lines as a warning. A per-file 32 KiB check would have caught 3 files in 2 repositories; the combined check
  catches 16 paths in 6.
- **R5, 278 to 67.** 0.4.0 treated a `CLAUDE.md` symlinked to `AGENTS.md` as a second file and compared
  the text with itself; in the tuning sample about half of the R5 findings came from that. 0.5.0 also
  compares only a file with its same-name ancestor by default, the pair one agent loads together.
- **R3b, R4, R6, C1 off by default.** Measured on the tuning sample: R3b 18 of 19 false positives, R4
  16 of 19, R6 13 of 17; C1 reports differences of convention, not errors. `preset:strict` keeps them
  for teams that want the candidates. Their patterns did not change; the strict counts are lower than
  0.4.0 only where 0.4.0 counted a symlink twice.

Run time with 0.5.0: at most 4.9 s, for the repository with 27 instruction files; 3.2 s for the one with
97,000 tracked files. Measured once each on a shared, busy machine, so treat them as upper bounds.

## What the real problems looked like

Paraphrased, with names and text changed, so the examples cannot be searched for.

**Text an agent never reads (R1c, error).** For example, a root `AGENTS.md` of about 20 KiB plus a
package `AGENTS.md` of about 13 KiB. Each file is reasonable alone; together they pass 32 KiB, so Codex
working inside that package reads the root file and only part of the package file, and does not say
so. This is the most common finding: 6 of 22 repositories. In 4 the total is a root file plus one or two
files below it, over by 0.3 KiB to 22 KiB; in 2 the root file alone is over, at 71 KiB and 213 KiB.

**Copies that have already drifted (R5a).** A package's `AGENTS.md` repeats eight lines of the root
file's "frontend quick reference". An agent in that package loads both. In two neighbouring lines the
copies already disagree (which icon library to use, how strict the typing rule is), so the agent gets
two versions of one rule. Another repository had a generated bootstrap file in a subdirectory that
repeats three lines of the root one.

**A known false positive (R5a).** One tuning repository keeps translated copies of its instruction files
under `docs/<language>/` and examples under `examples/`. All 54 same-name findings there are deliberate
copies. Since 0.6.0 such a repository turns the rule off for those paths with `[[overrides]]`
(`docs/rules.md`, R5a).

With `preset:strict`, the real ones among the sampled candidates:

- **A path that moved (R3b).** "Skills go in `skills/<name>/`", while that kind of skill now lives in
  another top-level directory.
- **History instead of a rule (R4a).** "PR #NNNN moved the internals; the compatibility layer is
  removed after its window ends": true when written, stale once the window passed.
- **A value copied from code (R6).** A file states the exact character limit and the dependency-age
  window that are set in the source and the build config; when the code changes, the file is wrong and nothing fails.

## Limits of this report

- 22 repositories, all popular and most of them AI tooling; smaller or older projects may differ.
- Labels are one reviewer's, with a second reviewer spot-checking; findings from one repository are not
  independent, so the intervals in `docs/rules.md` are optimistic.
- The checks ran at one commit per repository on 2026-11-03; the repositories have changed since.

## Error-only & cross-harness rerun (2026-12-07, 0.17.0)

Re-ran the same 22 exact baseline commits from `docs/field-report.md`, plus 20 public Codex repositories (`.codex/config.toml` / `AGENTS.override.md`) and 30 public Antigravity / `.agents/` / `GEMINI.md` repositories (discovered via GitHub code search, non-fork, anonymous).

1. **Before tuning `preset:default` (`v0.16.0`)**:
   - **22 baseline repos**: exit 1 rose from 6 / 22 (27.3%) in `0.5.0` to **14 / 22 (63.6%)** (`R1b` 20 in 8 repos, `S2` 199 in 8, `R5a` 67 in 3, `S14` 34 in 3, `R1c` 16 in 6, `P4` 5 in 1, `S1` 1 in 1).
   - **20 Codex repos**: exit 1 in **9 / 20 (45.0%)**; 0 FPs on `X1`–`X4`, 1 FP on `R1c` (a repo whose `.codex/config.toml` raised `project_doc_max_bytes = 98304` while `R1c` used hardcoded 32 KiB).
   - **30 `.agents/` / `GEMINI.md` repos**: exit 1 in **17 / 30 (56.7%)**; `G1`–`G3` caught 3 real `G3` loader-breaking errors on 1 of 8 `.agents/hooks.json` files (0 FPs), `G4`–`G5` 0 findings on 7 `mcp_config.json` files; **5 / 5 `R3a` findings were false positives** (backticked YAML keys like `test_flags` and naming prefix `Test_` on `.agents/rules/*.md`); `R1a` 24 KB also flagged a non-Antigravity 43 KB `GEMINI.md`.

2. **After tuning `preset:default` (`0.17.0`)**:
   - Moved soft guidance (`R1b` 200 lines, `S2` 500 lines, `GEMINI.md` 24 KB) and heuristic token matching (`R3a`, with tightened `Test[A-Z]`) to `preset:strict` (`S2` also in `preset:agentskills`), and let `R1c` honor `.codex/config.toml` `project_doc_max_bytes`.
   - **22 baseline repos**: exit 1 dropped to **11 / 22 (50.0%)** (every remaining failure is a hard 32 KiB overflow `R1c`, `SKILL.md` broken link `S14` or broken YAML `S1`, `P4` `globs:` bug, or `R5a` duplicate).
   - **20 Codex repos**: exit 1 dropped to **6 / 20 (30.0%)**; 0 `R1c` false positives (the `project_doc_max_bytes = 98304` repo now exits cleanly on Codex rules and reports only a genuine `A6` deprecated subagent tool).
   - **30 `.agents/` / `GEMINI.md` repos**: exit 1 dropped to **11 / 30 (36.7%)**; 0 `R3a` false positives, real `G3` hook errors and `H9` `defaultMode` bugs preserved.
   - **Runtime (before vs after `R3a` instruction-first skip + cached `discover` glob filters)**:
     - 97,348-file repository: **2.54 s -> 1.62 s** subprocess wall clock (in-process discovery down **1.10 s -> 0.31 s**).
     - 63,038-file repository: **3.10 s -> 1.20 s**.
     - 22,193-file Python/AI repository: **2.85 s -> 0.96 s** (in-process **4.93 s -> 0.68 s**, **7.3x faster**).
     - 2,103-file Codex repository: **2.63 s -> 0.28 s** (**9.5x faster**).

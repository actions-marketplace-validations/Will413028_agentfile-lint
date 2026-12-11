# Rules

For each rule: why a finding is a problem, where its default comes from, whether it runs by default or
only with `preset:strict`, and how often it was wrong when measured. Every key is documented in
`agentfile_lint/presets/default.toml`; `agentfile-lint --list-rules` prints the effective levels.

Every rule in the table except `allowlist` and `disable` has an id and an alias (the name after the level in
`--list-rules`); `allowlist`, `disable` and `E0` have only their id. The alias works wherever the id does:
`[rules.file-lines]` is `[rules.R1b]`, an allowlist entry may say `rule = "file-lines"`, and an override
may say `rules = { file-lines = "off" }`. Each config file is resolved on its own before merging, so a
repo's `[rules.file-lines]` overrides a preset's `[rules.R1b]`; one file that names a rule both ways
fails (exit 2). Findings and error messages always print the id.

Fixes (`--fix`, docs/design.md, Fixes): only `allowlist` and `disable` findings carry one; no R, C, S,
H, M or E0 rule fixes anything, since its fix would rewrite instruction content or settings the tool
cannot judge. R5a in particular gets no fix and no suggestion: in a measured sample of 67 R5a findings,
54 were translated copies or examples that deleting the line would break, and telling them apart is a
path heuristic, not an objective check.

Each id is one check with one level (docs/adr/0005). The ids R1 and R5 of 0.6.0 and their aliases
`size` and `duplicates` were split in 0.7.0 and fail the configuration with a message naming the new
ids; R4 and `rot` now name R4a only. R4b and `narrative-words` were removed in 0.12.0 and fail the
configuration with a message saying to delete them (docs/adr/0010).

| Rule | Alias | Checks | Kind | Default | `preset:strict` |
|---|---|---|---|---|---|
| [R1a](#r1a-to-r1e-size) | `file-bytes` | bytes per file | objective | error (`.agents/rules/*.md` 24,000 B) | error (`+ GEMINI.md` 24,000 B) |
| [R1b](#r1a-to-r1e-size) | `file-lines` | lines per file | objective guidance | off | error (200 lines) |
| [R1c](#r1a-to-r1e-size) | `path-bytes` | combined bytes of the files on a path | objective | error (32 KiB or `.codex/config.toml`) | same |
| [R1d](#r1a-to-r1e-size) | `line-length` | characters per line | objective | off | off |
| [R1e](#r1a-to-r1e-size) | `file-chars` | characters per file Claude Code loads on demand | objective | error (40,000 characters) | same |
| [R2](#r2-shape) | `shape` | required headings and file shape | objective, needs config | error | same |
| [R3a](#r3a-test-names) | `test-names` | a backticked test name is defined | objective match, heuristic token filter | off | error |
| [R3b](#r3b-path-references) | `path-refs` | a backticked path exists | heuristic | off | error |
| [R3c](#r3c-spec-references) | `spec-refs` | a `§N` reference matches a spec heading | objective, needs config | error | same |
| [R4a](#r4a-dated-references) | `dated-refs` | dates and issue numbers | heuristic | off | error |
| [R5a](#r5a-duplicates) | `ancestor-duplicates` | lines a file repeats from an ancestor file | objective match, heuristic intent | error (same-name pairs) | error (any pair) |
| [C1](#c1-claudemd) | `claude-md` | `CLAUDE.md` only imports `AGENTS.md` | convention | off | error |
| [S1](#s1-to-s14-skillmd) | `skill-yaml` | `SKILL.md` frontmatter is valid YAML and a mapping | objective | error | same |
| [S2](#s1-to-s14-skillmd) | `skill-lines` | `SKILL.md` has fewer than 500 lines | objective guidance (`preset:strict` / `agentskills`) | off | error |
| [S3](#s1-to-s14-skillmd) | `skill-listing-chars` | `description` plus `when_to_use` fit `max_chars` (1536) | objective | error | same |
| [S4](#s1-to-s14-skillmd) | `skill-metadata-map` | `metadata` is a map | objective | error | same |
| [S5](#s1-to-s14-skillmd) | `skill-frontmatter` | `SKILL.md` has frontmatter | objective, for upload (`preset:agentskills`: error) | off | off |
| [S6](#s1-to-s14-skillmd) | `skill-name-length` | `name` is 1 to 64 characters | objective, for upload (`preset:agentskills`: error) | off | off |
| [S7](#s1-to-s14-skillmd) | `skill-name-chars` | `name` characters | objective, for upload (`preset:agentskills`: error) | off | off |
| [S8](#s1-to-s14-skillmd) | `skill-name-dir` | `name` equals the directory name | objective, for upload (`preset:agentskills`: error) | off | off |
| [S9](#s1-to-s14-skillmd) | `skill-description` | `description` is 1 to 1024 characters | objective, for upload (`preset:agentskills`: error) | off | off |
| [S10](#s1-to-s14-skillmd) | `skill-compatibility` | `compatibility` is 1 to 500 characters | objective, for upload (`preset:agentskills`: error) | off | off |
| [S11](#s1-to-s14-skillmd) | `skill-keys` | only the specification's six frontmatter keys | objective, for upload (`preset:agentskills`: error) | off | off |
| [S12](#s1-to-s14-skillmd) | `skill-name-refused` | no character Claude Code refuses in `name` or the directory name | objective | error | same |
| [S13](#s1-to-s14-skillmd) | `skill-compaction-tokens` | the body fits the tokens Claude Code keeps after compaction (`max_tokens`, 5000) | estimate | off | error |
| [S14](#s1-to-s14-skillmd) | `skill-links` | a relative Markdown link points to a tracked file or directory | objective | error | same |
| [P1](#p1-to-p5-rule-files) | `rule-yaml` | a rule file's frontmatter is valid YAML | objective | error | same |
| [P2](#p1-to-p5-rule-files) | `rule-paths-type` | `paths` is a glob or a list of globs | objective | error | same |
| [P3](#p1-to-p5-rule-files) | `rule-paths-match` | every `paths` pattern matches a tracked file | objective | error | same |
| [P4](#p1-to-p5-rule-files) | `rule-paths-key` | no key that looks like a misspelt `paths` | objective match, inferred intent | error | same |
| [P5](#p1-to-p5-rule-files) | `rule-paths-item` | every item of the `paths` list is a string | objective | error | same |
| [H1](#h1-to-h9-hooks) | `settings-json` | a settings file is valid JSON and an object | objective | error | same |
| [H2](#h1-to-h9-hooks) | `hooks-event` | hook event names are documented ones | objective | error | same |
| [H3](#h1-to-h9-hooks) | `hooks-shape` | `hooks`, event lists, matcher groups and handler lists have the documented shape | objective | error | same |
| [H4](#h1-to-h9-hooks) | `hooks-type` | every hook handler has a documented `type` | objective | error | same |
| [H5](#h1-to-h9-hooks) | `hooks-required` | every hook handler has its type's required fields | objective | error | same |
| [H6](#h1-to-h9-hooks) | `hooks-empty-command` | a command hook's `command` is not empty | objective | error | same |
| [H7](#h1-to-h9-hooks) | `hooks-command-path` | a script a hook command runs from the project directory exists | objective | error | same |
| [H8](#h1-to-h9-hooks) | `hooks-command-exec` | a script a hook command runs directly has execute permission | objective | error | same |
| [H9](#h1-to-h9-hooks) | `settings-misplaced-key` | a settings file has no top-level key that belongs somewhere else | objective | error | same |
| [A1](#a1-to-a7-subagent-files) | `agent-yaml` | a subagent file's frontmatter is valid YAML and a mapping | objective | error | same |
| [A2](#a1-to-a7-subagent-files) | `agent-frontmatter` | a subagent file has frontmatter | objective, `ignore` for files that are not subagents | error | same |
| [A3](#a1-to-a7-subagent-files) | `agent-name` | a subagent file has a `name` | objective | error | same |
| [A4](#a1-to-a7-subagent-files) | `agent-description` | a subagent file has a `description` | objective | error | same |
| [A5](#a1-to-a7-subagent-files) | `agent-duplicate-name` | no two subagent files in one agents directory share a `name` | objective | error | same |
| [A6](#a1-to-a7-subagent-files) | `agent-tools` | every entry of a subagent file's `tools` names a tool Claude Code knows | objective | error | same |
| [A7](#a1-to-a7-subagent-files) | `agent-disallowed-tools` | every entry of a subagent file's `disallowedTools` names a tool Claude Code knows | objective | error | same |
| [M1](#m1-to-m4-mcpjson) | `mcp-json` | `.mcp.json` is valid JSON and an object | objective | error | same |
| [M2](#m1-to-m4-mcpjson) | `mcp-servers` | servers sit under an `mcpServers` object | objective | error | same |
| [M3](#m1-to-m4-mcpjson) | `mcp-type` | every server entry is an object with a documented `type` | objective | error | same |
| [M4](#m1-to-m4-mcpjson) | `mcp-required` | every server has `command` (stdio) or `url` | objective | error | same |
| [D1](#d1-to-d4-reference-docs) | `doc-bytes` | reference doc bytes (`max_bytes`, 45,000) | objective | error | same |
| [D2](#d1-to-d4-reference-docs) | `doc-lines` | reference doc lines (`max_lines`, 800) | objective | error | same |
| [D3](#d1-to-d4-reference-docs) | `doc-line-chars` | reference doc line length (`max_chars`, 1,500) | objective | error | same |
| [D4](#d1-to-d4-reference-docs) | `doc-links` | relative Markdown links target tracked files or dirs | objective | error | same |
| [X1](#x1-to-x4-codex-config) | `codex-toml` | `.codex/config.toml` is valid TOML | objective | error | same |
| [X2](#x1-to-x4-codex-config) | `codex-project-doc` | `project_doc_max_bytes` and fallback names types | objective | error | same |
| [X3](#x1-to-x4-codex-config) | `codex-mcp-servers` | each `mcp_servers` entry has `command` or `url` | objective | error | same |
| [X4](#x1-to-x4-codex-config) | `codex-skills` | `[skills]` config entries have valid shape | objective | error | same |
| [G1](#g1-to-g5-antigravity) | `agy-hooks-json` | `hooks.json` is valid JSON and an object | objective | error | same |
| [G2](#g1-to-g5-antigravity) | `agy-hooks-events` | hook entries use documented events and `enabled` | objective | error | same |
| [G3](#g1-to-g5-antigravity) | `agy-hooks-handlers` | hook handlers match event shape and set `command` or `prompt` | objective | error | same |
| [G4](#g1-to-g5-antigravity) | `agy-mcp-json` | `mcp_config.json` has an `mcpServers` object | objective | error | same |
| [G5](#g1-to-g5-antigravity) | `agy-mcp-servers` | each `mcpServers` entry sets `command`, `url`, or `serverUrl` | objective | error | same |
| [allowlist](#allowlist) | — | exceptions are current and still needed | objective | as the entry's rule | same |
| [disable](#disable) | — | per-line directives are well formed and still needed | objective | error | error |

## How the rates were measured

A rule runs by default only if its findings are facts, or if on a held-out sample of repositories (not
used to tune it) 9 to 20 labelled findings give a Wilson 95% upper bound on the false-positive rate of
at most 30% (docs/adr/0003). The rates below come from that measurement (2026-11-03):

- Sample: the most-starred public repositories with an `AGENTS.md` or `CLAUDE.md` at the root, in star
  order from `gh search repos "stars:>5000" --sort stars`. The first 12 are the tuning sample, the next
  10 the held-out sample. Each was cloned at a recorded commit and checked with no config.
- Labels: up to 20 findings per rule, drawn at random, each labelled true problem, false positive or
  undecidable by one reviewer with a second reviewer spot-checking. Rate = false / (true + false);
  undecidable findings are listed apart.
- Interval: Wilson score interval, 95%. Findings from one repository are not independent, so every
  interval here is optimistic. Repositories are not named (they did nothing wrong by not using this
  tool's conventions).
- Heuristic rules were labelled on the tuning sample with 0.4.0. Their patterns have not changed since;
  0.5.0 only stops counting a same-directory symlink as a second file, which removed findings that were
  all false positives.

## R1a to R1e size

Why: agents read these files every session, and some stop reading past a limit. Codex reads `AGENTS.md` from the repository root
down to the working directory and stops adding files once their combined size reaches
`project_doc_max_bytes`, 32 KiB by default; text past that is silently not read
([Codex: AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)). Claude Code asks for
fewer than 200 lines per `CLAUDE.md`, because longer files use more context and reduce adherence, and
reads `AGENTS.md` when there is no `CLAUDE.md`
([Claude Code: memory](https://code.claude.com/docs/en/memory)). Claude Code also gives only the start
of a file it loads on demand when the file is over 40,000 characters with a 200K context (150,000 with
a 1M context, 200,000 on Claude Opus 4.6 and Sonnet 4.6), with a note telling Claude to read the rest
with the Read tool, and warns at startup about large files (same page, "Claude ignores the end of my
subdirectory CLAUDE.md", read 2026-11-06).

Default: `AGENTS.override.md` and `AGENTS.md` files on one path (with same-directory `AGENTS.override.md`
shadowing `AGENTS.md`) that total over 32,768 bytes—or the repository's `.codex/config.toml`
`project_doc_max_bytes` when set via `codex_config = true`—are an error (R1c, reported on the
file where the total first exceeds the limit); `.agents/rules/*.md` over 24,000 bytes are an error
(R1a); a file Claude Code loads on demand over 40,000 characters is an error (R1e).
`GEMINI.md` over 24,000 bytes (`R1a`) and `AGENTS.md`/`CLAUDE.md` over 200 lines (`R1b`) are `off` by
default and `error` in `preset:strict`: Gemini CLI shares the `GEMINI.md` filename, and Claude Code's
200-line figure is guidance rather than a silent truncation. Per-line character limits (`R1d` `max_chars`)
and custom `R1a`/`R1b` entries are yours to add. Each id has its
own level, so an allowlist entry for the 200-line limit does not hide the 32 KiB limit on the same
file. Lines are counted, and every rule's line numbers given, by LF, CRLF and a lone CR only, as
`grep -n` counts them; form feed and U+2028 do not end a line.

R1e, the files and the count:

- Files (`[[rules.R1e.limits]]`, first match wins): the ones the page lists, at their default
  globs: `CLAUDE.md` and `CLAUDE.local.md` in a subdirectory (`*/**/CLAUDE.md`,
  `*/**/CLAUDE.local.md`), rules in a subdirectory's `.claude/rules/` (`*/**/.claude/rules/**/*.md`),
  and path-scoped rules in the root `.claude/rules/` (`.claude/rules/**/*.md` with
  `frontmatter_key = "paths"`: the entry applies only when the frontmatter parses and has a `paths`
  key, whatever its value; Claude Code loads a rule without one, or with frontmatter it cannot parse,
  at launch, so the next entry, `.claude/rules/**/*.md` without `max_chars`, sets no limit for it; the
  two come before `*/**/CLAUDE.md`, which would otherwise match `.claude/rules/x/CLAUDE.md`).
  The root `CLAUDE.md`, `.claude/CLAUDE.md` (an entry with no `max_chars`, which sets no limit) and the
  root `CLAUDE.local.md` load at launch and are given whole up to 4 MiB, so they have no limit. "Root"
  is the repository root, where a session usually starts; a session started in a subdirectory loads
  that directory's files at launch instead. A file must also be an instruction file (`[discover]
  globs`): the default globs include `**/CLAUDE.local.md` and `**/.claude/rules/**/*.md`.
- Count: characters as `wc -m` counts them (code points; a CR is a character, so CRLF counts two),
  after removing the frontmatter (a first line `---` to the next line `---`) and block-level HTML
  comments, then trimming whitespace at both ends, as Claude Code measures the text it loads (its
  code, 2.1.317 and 2.1.319; the page says only `wc -m`, and Claude Code itself counts UTF-16 units, so
  a character outside the Basic Multilingual Plane, such as an emoji, counts one here and two there).
  A comment block is a line that starts, after up to 3 spaces and outside a fenced code block, with
  `<!--`, through the end of the line holding `-->` and the empty lines after it; its comments are
  removed and any other text on those lines stays. An inline comment, one in a code block and an
  unclosed one count. A comment line indented by up to 3 spaces inside a list item is removed here but
  kept by Claude Code, so such a file counts a few characters less; one after a block quote's `>` is
  kept, as by Claude Code. `[shared.size] excluded_blocks` does not apply:
  Claude reads those blocks.
- 1M context: set your own limit, for example `max_chars = 150000` in each entry; the limits list
  replaces the preset's as a whole.
- Not checked: files brought in with `@path` imports (each counts against the limit on its own; R1e
  sees only discovered files), `~/.claude/rules/`, and the combined size of all instruction files,
  which Claude Code warns about at a total the page does not state. A rules file named `*.local.md`
  is found only with `extend_globs = ["**/.claude/rules/**/*.local.md"]` (the `.local.md` rule of
  File discovery), and rules reached through a directory symlink under `.claude/rules/` are not
  found. A subdirectory `CLAUDE.md` that is a symlink to the `AGENTS.md` beside it is analyzed as
  that `AGENTS.md` (one file, two names), which R1e's default does not list; at 40,000 characters it
  is at least 40,000 bytes, so the default R1c reports it as an error. R1b's 200 lines covers
  `AGENTS.md` and `CLAUDE.md` only, not `CLAUDE.local.md` or rules files.

Blind spot: R1e covers only the files above. A root `CLAUDE.md` under 200 lines with long or non-ASCII
lines passes, and R1c reads `project_doc_max_bytes` from `.codex/config.toml` when present, whereas custom
`project_doc_fallback_filenames` are not modeled by default; a byte or character limit for other
files is yours to add with R1a or R1e.

Measured: on the 22-repository sample (2026-11-03), `0.5.0` found 16 R1c errors in 6 repositories (all paths over 32 KiB; 2 single files over on their own) and 20 R1b findings. R1e (2026-11-06): 42 files checked, largest 13,370 characters, 0 findings. On a 20-repository public Codex sample (2026-12-07), `R1c` caught 4 real `AGENTS.override.md` overflows in one 22-file monorepo and avoided a false positive on one repo that raised `project_doc_max_bytes = 98304` in `.codex/config.toml` (co-located `AGENTS.override.md` shadowed `AGENTS.md` cleanly in 4 repos). On a 30-repository `.agents/`/`GEMINI.md` sample (2026-12-07), `R1a` caught 2 `.agents/rules/*.md` files over 24,000 bytes (61 KB and 26 KB) in one repo, while moving `GEMINI.md` to `preset:strict` avoided flagging a non-Antigravity 43 KB `GEMINI.md` by default.

## R2 shape

Why: when every module's file has the same sections in the same order, an agent (and a reviewer) knows
where to look, and a missing section is visible.

Default: on, but `shapes` is empty, so it checks nothing until a repository lists its shapes.

Measured: not measured; nothing to check with no config.

## R3a test names

Why: a test named as a guard ("keep `test_login_redirects` green") that no longer exists sends the agent
looking for it, and the guard the line promises is gone.

Default: `off` in `preset:default`, `error` in `preset:strict`, for Go (`func TestX(` in `*_test.go`) and Python (`def test_x(` in `test_*.py`,
`*_test.py`). A language with no tracked test file is skipped. The Go name regex requires an uppercase second letter (`Test[A-Z][A-Za-z0-9_]*`) so naming prefixes such as `Test_` are ignored.

Measured: 0 findings on the 22-repository sample (2026-11-03). However, on a 30-repository `.agents/`/`GEMINI.md` sample (2026-12-07), all 5 `R3a` findings in 2 repositories were false positives (backticked snake_case YAML config keys like `test_flags` and naming conventions like `Test_`), so `R3a` moved from `preset:default` to `preset:strict` (`0` FPs in default).

## R3b path references

Why: a path that no longer exists points the agent at the wrong place.

Default: off. Telling a path in this repository from an example, a placeholder, a path in another
repository or a path relative to each package is a guess; `base_dirs`, `source_roots` and
`ignore_patterns` help once you know your layout.

Measured (tuning sample, 0.4.0): 18 of 19 false positives, 95% (Wilson 95%: 75.4% to 99.1%); 1
undecidable. False positives were external or placeholder paths, paths relative to each package, build
output and negated examples ("not `src/__tests__/`").

## R3c spec references

Why: `§3.2` in an instruction file stops pointing anywhere once the spec is renumbered.

Default: on, but `specs` is empty, so it checks nothing until a repository maps instruction files to
their spec document. `spec` may be a single tracked file path or a glob pattern (for example
`docs/{1}/*.md`) when a specification is split across multiple files; matched tracked files are
searched together for numbered headings.

Measured: not measured; nothing to check with no config.

## R4a dated references

Why: dates and issue numbers describe a moment. The file should state the rule that holds now; history
belongs in the changelog or the commit, where it cannot go stale in front of an agent.

Default: off. Dates and issue numbers are also used as citations. `preset:strict` turns it on at `error`.
A date inside a path, file name or date-prefixed slug is treated as a name (`ignore_token_patterns`).

Measured (tuning sample, 0.4.0, R4a and the removed R4b counted together): 16 of 19 false positives, 84%
(Wilson 95%: 62.4% to 94.5%); 1 undecidable. Most false positives were issue numbers cited as the source
of a rule ("(#1234)"); the true problems described change history ("PR #1234 moved ...").

R4b (`narrative-words`) was removed in 0.12.0; see [ADR 0010](adr/0010-remove-r4b-narrative-words.md).

## R5a duplicates

Why: an agent that loads a file and its ancestor reads a duplicated line twice, and the two copies drift
apart (one gets edited, the other does not). `R5b` (`sibling-duplicates`) and `R6` (`constants`) were
removed in 0.15.0 (docs/adr/0011).

Default: R5a on at `error`, only for a file and a same-name file in an ancestor directory (`AGENTS.md`
and `sub/AGENTS.md`, the pair one agent loads together (`[shared.duplicates] ancestor_pairs =
"same-name"`). Lines must be at least 40 characters and identical after collapsing whitespace and
dropping list markers; headings are skipped. `preset:strict` sets `ancestor_pairs = "any"`.

Measured, default pairs (held-out sample): 0 of 13 false positives (Wilson 95%: 0% to 22.8%), from two
repositories; one false positive would have failed the 30% bar. Known false-positive class: in the
tuning sample, all 54 same-name findings came from one repository and were deliberate copies
(translations under `docs/<language>/`, `examples/`). Such a repository turns R5a off for those
paths with `[[overrides]]` (`paths = ["docs/**", "examples/**"]`, `rules = { R5a = "off" }`).
An override silences the findings on the files it matches. To leave copies out of the comparison
altogether, list them in `[shared.duplicates] exclude` (globs, default none): an excluded file is
neither compared nor reported, so the original is not reported either.

## C1 CLAUDE.md

Why: with `CLAUDE.md` containing only `@AGENTS.md` (or being a symlink to it), Claude Code and every
other agent read the same text, kept in one place.

Default: off. It is this tool's convention, not an error: many repositories keep real content in
`CLAUDE.md` on purpose. `mode = "forbid"` requires that there is no `CLAUDE.md` at all.

Measured: not a false-positive rate. On the tuning sample 0.4.0 reported 30 findings, all differences
of convention: a `CLAUDE.md` with its own content, or a `CLAUDE.md` symlinked to `AGENTS.md`, which 0.4.0
did not recognize as the import. 0.5.0 with `preset:strict` reports 26 of them.

## allowlist

Why: a debt exception without an end date becomes permanent without anyone deciding so. Every allowlist
entry has a reason and an expiry date at most `max_days` (90) ahead; an expired entry, a miscounted
entry, or one that no longer suppresses anything fails at `error` (exit 1), even when the entry's
rule is `off` or the path is not an analyzed file (docs/adr/0011). A path that is meant to differ
for good goes in `[[overrides]]` instead, with a required reason; each glob of an override that matches
no analyzed file is an `error` finding (rule `allowlist`) on the config file that wrote it (an
inherited one is removed with `unset`), so stale overrides are caught without hiding behind warnings.

Default: on, from your config only; with no entries it reports nothing. Run CI on a weekly schedule
so expired entries are caught promptly.

Fix (safe, entries written in the config file the run loads): lower `count` to n; remove an entry
whose file no longer violates its rule. No fix for n > `count`, an expired entry, or an entry for a
file the run did not analyze.

Measured: objective, so no false-positive rate.

## disable

Why: a false positive on one line should be fixable next to that line, but an exception without a
reason or one that no longer applies is as bad as an allowlist entry without them.
`<!-- agentfile-lint-disable-next-line R5a -- reason -->` on a line of its own drops the named rules'
findings on the next line (docs/design.md, Per-line directives). A malformed directive (no id, no
reason, an unknown id or a whole-file rule: `R1a`, `R1b`, `R1c`, `R1e`, `C1`) is an error; a named rule with no
finding on the next line is an `error`.

Default: on; with no directives it reports nothing. No level or override changes it.

Fix: a directive whose every rule suppresses nothing is removed (safe); unused ids of a directive
that still suppresses something are removed and the reason stays (unsafe, `--unsafe-fixes`).
Malformed directives get no fix.

Measured: objective, so no false-positive rate.

## S1 to S14 SKILL.md

Why: a `SKILL.md` has two kinds of reader, and they disagree. Claude Code ignores a frontmatter field
it does not know, takes a `name` that differs from the directory (or no `name` at all), and when the
YAML does not parse it still loads the skill, with no fields set, so Claude cannot match the
`description`
([Claude Code skills](https://code.claude.com/docs/en/skills), "Frontmatter reference", "Skill not
triggering"). claude.ai upload, the Skills API and `package_skill.py` follow the
[Agent Skills specification](https://agentskills.io/specification) and fail with a hard error on any
key outside its six (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`)
(the same page, "Using skill frontmatter outside Claude Code"). So every S id belongs to the readers
it protects, and the default preset turns on the ids for Claude Code:

| Id | Reader (on in) | Finding | Source |
|---|---|---|---|
| S1 | both (default) | the frontmatter is not valid YAML (reported at the parse error's line), has no closing `---`, or is not a mapping | Claude Code: "If the YAML between the markers doesn't parse, the skill still loads with no fields set"; specification: "must contain YAML frontmatter" |
| S2 | both (`preset:strict` / `agentskills`) | the file has 500 lines or more (whole file, counted like R1b) | both: "Keep `SKILL.md` under 500 lines" |
| S3 | Claude Code (default) | `description` and `when_to_use` together are more than `max_chars` (default 1536) characters | Claude Code: "the combined `description` and `when_to_use` text is truncated at 1,536 characters in the skill listing" |
| S4 | Claude Code (default) | `metadata` is present and not a map | Claude Code: "drops a value that isn't a map" |
| S5 | upload (`preset:agentskills`) | no frontmatter: the first line is not `---` | specification: "must contain YAML frontmatter" |
| S6 | upload (`preset:agentskills`) | `name` is missing, not a string, empty, or longer than 64 characters | specification: "Must be 1-64 characters" |
| S7 | upload (`preset:agentskills`) | `name` is not lowercase, has a character other than a letter, digit or `-`, starts or ends with `-`, or contains `--` | specification, `name` field |
| S8 | upload (`preset:agentskills`) | `name` differs from the name of the directory that holds the file (not checked for a `SKILL.md` at the repository root, whose directory name depends on the checkout) | specification: "Must match the parent directory name" |
| S9 | upload (`preset:agentskills`) | `description` is missing, not a string, blank, or longer than 1024 characters | specification: "Must be 1-1024 characters" |
| S10 | upload (`preset:agentskills`) | `compatibility` is present and not a string of 1 to 500 characters | specification: "Must be 1-500 characters if provided" |
| S11 | upload (`preset:agentskills`) | a top-level key outside the six | Claude Code, "Using skill frontmatter outside Claude Code" |
| S12 | Claude Code (default) | `name`, or the name of the directory that holds the file, has a character Claude Code refuses: `<` or `>`; a control or format character (zero-width, direction-changing); a private-use or unassigned character; a blank other than a plain space; a space at the start or end or two in a row | Claude Code, "Characters a skill name can't hold": a refused `name` is not shown in the `/` menu and does not invoke the skill; a refused directory name keeps the skill from loading, except in a plugin's `skills/`, where the characters become hyphens |

| S13 | Claude Code (`preset:strict`) | the body (the file without its frontmatter) is estimated at more than `max_tokens` (default 5000) tokens (whole file) | Claude Code, "Skill content lifecycle": after compaction it re-attaches each invoked skill, "keeping the first 5,000 tokens of each" |

| S14 | both (default) | an inline Markdown link in the body whose relative target is not a tracked file or directory | specification, "File references": "When referencing other files in your skill, use relative paths from the skill root"; the link is how a skill sends the agent to its reference files |

Default: S1, S3, S4, S12 and S14 at `error`; S2 (`off` by default) is `error` in both `preset:strict` and `preset:agentskills`; S5 to S11 `off` (Claude Code accepts what they report; `preset:agentskills` sets S2 and S5 to S11 to `error`); S13
`off` (an estimate; `preset:strict` sets it to `error`). A
repository that uploads its skills to claude.ai or the Skills API adds
`extends = ["preset:agentskills"]`, which combines with `preset:strict`
in either order; a single id can also be turned on with its level or a raising override, and an id
for a reader you do not write for can be turned off. `[discover] skill_globs = []` stops discovering
`SKILL.md` files.

Readings:

- YAML is parsed by the vendored PyYAML 6.0.3 (docs/adr/0007), and every scalar is read as its text,
  without YAML 1.1 type resolution: `description: yes` is the string `yes` and `version: 2026-02-30`
  is not an error, as YAML 1.2 parsers read them; `name: 12` is the name `12`, as `skills-ref`'s
  strictyaml reads it (YAML 1.1 and the YAML 1.2 core schema read the number 12). Merge keys (`<<`)
  are applied. A duplicate key is S1, as YAML 1.2 parsers and strictyaml reject it; a mapping key
  that is not a scalar (`[a, b]: 1`) is S1 too, without a claim about Claude Code, since readers
  differ on it. A block-scalar `name` (`name: |`) is read without its final line break. Flow collections (`[a, b]`) are valid YAML, read by both readers, and not
  reported; `skills-ref` rejects them because strictyaml does. An empty frontmatter block is no
  fields, not an error.
- Lengths count Unicode characters (code points) after YAML parsing. S6 to S8 compare `name` after
  stripping surrounding blanks and NFKC normalization.
- S7 follows `skills-ref` rather than the specification's `a-z` example: the specification says
  "unicode lowercase alphanumeric characters (a-z, 0-9)", which reads two ways, and `skills-ref`
  accepts any Unicode lowercase letter or digit (`données` passes).
- S3's limit is `[rules.S3] max_chars`, default 1536, Claude Code's default for its
  `skillListingMaxDescChars` setting; this tool does not read Claude Code settings, so a repository
  that changed the setting sets the same value here.
- S13 has no tokenizer: it counts four ASCII characters or one other character as a token, which is
  near English prose and code (about four characters a token) and near CJK text (about one). The real
  count depends on the model, so the rule is off by default and never more than a hint that the end
  of a long skill is what a compacted session loses. `[rules.S13] max_tokens` changes the limit.
- S14 reads inline links (`[text](target)`, with or without a title) in the body, outside fenced
  code, code spans and HTML comments. The target is resolved from the directory of the `SKILL.md`,
  after removing `#fragment` and `?query` and decoding `%20`; it must be a tracked file or a
  directory that holds one, with the same letter case (a checkout on Linux is case-sensitive). Not
  read: images, reference-style links, a link whose `[` is escaped, a target with a URL scheme, an anchor, a leading `/`, a
  placeholder (`{`, `<`, `$`), a bare word without `/` or `.` (`[text](url)` in an example), and a
  target outside the repository, below a tracked symlink or submodule, or in a directory a
  `--no-git` walk skips. Indented code blocks are read like prose (a nested list is indented the same
  way), so an example link there is reported. A link that leaves the skill's own directory is not reported when
  its target exists, although it breaks once the skill is installed on its own.
- S10 also reports an empty string, which the specification excludes and `skills-ref` accepts.
- S12 follows the documented list; which code points count as unassigned follows the Unicode version
  of the Python that runs the check.
- Not checked: the types of `metadata` values (`skills-ref` does not check them and neither reader
  breaks on them); fields only Claude Code reads.

Per-line directives cannot name S ids (docs/design.md, File families); use an allowlist entry or an
override.

Measured: objective, so no false-positive rate. On the 22-repository sample of docs/field-report.md
(1695 `SKILL.md` files, 2026-11-06): with the default preset, S1 reports 1 file, S2
199 files in 8 repositories and S12 none; with `preset:agentskills`, S5 reports 4, S7 30, S8 29, S10 3 and S11 877
files. Compared file by file with `skills-ref` (which fails 929 files), 1435 files get the same
verdict and the same checks; the other 260 all use a flow collection that strictyaml rejects (S1
there, valid YAML here, so those files show only their other findings, mostly S11). R and C findings
on the sample are the same as 0.8.0's.

S14 on the same sample (2026-11-13; 1305 relative links in the 1695 files): 34 findings in 3
repositories, read one by one, all real. 23 are in skills copied into another tool's directory with
their links left as they were, 6 point to a sibling skill that does not exist, and 5 are the tail of a
web URL written as a relative path. Four other candidate checks counted on the sample the same day
found nothing and were not built: relative links in instruction files (436 links), `@path` imports
(17), subagent frontmatter (4 files) and hook commands that name a script in the repository (3).

## P1 to P5 rule files

Why: a Markdown file in `.claude/rules/` loads in every session unless its frontmatter has `paths`,
and then only once Claude reads a file a pattern matches
([Claude Code memory](https://code.claude.com/docs/en/memory), "Organize rules with `.claude/rules/`").
A mistake in the frontmatter is never an error: the file silently gets the other behaviour than the
one written. Either a rule meant for one directory is in every session's context, or a rule is never
loaded at all. Each id is one such case:

| Id | Finding | What Claude Code does |
|---|---|---|
| P1 | the frontmatter is not valid YAML even after Claude Code's second attempt (below; reported at the parse error's line) or has no closing `---` | "If the YAML between the markers doesn't parse, Claude Code ignores the frontmatter and loads the rule as if it had no `paths`" |
| P2 | `paths` holds no pattern: a number, a boolean, a mapping, no value, an empty string, an empty list or a list without a string | the rule loads in every session |
| P3 | a `paths` pattern matches no tracked file | the rule never loads through that pattern |
| P4 | there is no `paths`, but a key in `[rules.P4] keys` (default `path`, `glob`, `globs`) or `paths` in another case (`Paths`) | "`paths` is the only field Claude Code reads from a rule; any other field is ignored without an error": the rule loads in every session |
| P5 | one or more items of the `paths` list are not strings, and at least one is | those items are ignored; the other patterns work |

Every row was measured with Claude Code 2.1.323 in a temporary git
repository: one rule file per case, each with its own marker text, and a headless session asked which
markers it has, once at launch and once after reading a file the patterns match. The same runs gave
the pattern readings below.

Readings:

- Runs on instruction files inside a `.claude/rules/` directory at any depth (the default globs
  discover them; a symlink in `.claude/rules/` is read through the link). A rule file without
  frontmatter, or without `paths` and without a look-alike key, is the documented always-on form and
  reports nothing.
- Patterns are relative to the directory that holds the rule's `.claude` folder, as documented.
- Claude Code parses a frontmatter twice. When the YAML does not parse, it puts the value of every
  `key: value` line that does not start and end with the same quote and holds a YAML special
  character in double quotes and
  parses again, so `paths: **/*.ts` and `paths: {src,lib}/**`, which are not valid YAML, work and are
  not reported, and neither is a broken value of another key (`description: [draft`). The second
  attempt does not reach list items: `- **/*.ts` under `paths:` is P1 (measured: the rule loads in
  every session). Quote patterns in a list.
- `paths` is a YAML list or a comma-separated string; a comma inside braces belongs to its pattern
  (`"docs/**, src/**/*.{js,ts}"` is two patterns).
- A pattern is read as Claude Code reads it: without a slash it matches at any depth (`*.ts`), a
  leading `/` anchors it to the base directory, `*` and `?` stay inside one directory, a `**`
  segment crosses directories (beside other characters, as in `a**b`, it is a `*`), `{a,b}` expands,
  `[abc]` is a bracket expression, letter case is ignored (`SRC/**` matches `src/`; measured on
  macOS), and a pattern that matches a directory matches every file in it (`src`, `src/`), while a
  trailing `/` on a file's name matches nothing. A `[` that opens no bracket expression matches
  nothing, as documented, and so does a pattern that starts with `./` (measured).
- Scalars follow the YAML 1.2 core schema, as Claude Code's reader does: `paths: yes` is the pattern
  `yes` (P3 when no file has that name), not a boolean; `paths: 123` and `paths: 1e3` are numbers
  (P2) and `paths: "123"` is a pattern.
- P3 is skipped for a pattern in a syntax this tool does not read (a leading `!`, extended globs such
  as `@(a|b)`, POSIX classes such as `[[:alpha:]]` and set operators such as `[a--b]` in a bracket
  expression). Brace expansion follows Claude Code's documented
  budget: the patterns of one `paths` list share 1,000 expanded patterns, and a pattern that would
  pass it is used unexpanded, its braces literal.
- P3 looks at tracked files (with `--no-git`, the walked files). A pattern for files that are
  generated or ignored (`dist/**`) matches none of them: turn P3 off for that rule file with an
  override, or accept the entry in the allowlist. Per-line directives cannot name P ids: their
  findings are on frontmatter lines, where a comment cannot be written.
- P4 infers intent: `globs` is the key other tools use for the same purpose. A rule file that sets
  both `paths` and such a key is not reported. `keys = []` leaves only the case check.
- Not checked: rule files in `~/.claude/rules/` (outside the repository), and whether a symlink's
  target is outside the working directory (Claude Code asks for approval before loading those).

The measurements above are of rule files in the root `.claude/rules/`. A rule file in a
subdirectory's `.claude/rules/` loads on demand, not at launch (documented, not measured here: "rules
that load on demand, including path-scoped rules and rules in nested `.claude/rules/` directories"),
so for those files "loads in every session" in the table reads "loads without its path scope", which
is what the finding says.

Measured: objective except P4's intent. On the 22-repository sample of docs/field-report.md
(2026-11-13) only 2 repositories have rule files, 7 in all: P4 reports 5 of them, all in one
repository and all real (a `globs` list of patterns under a `description`, the form another tool
reads; Claude Code applies none of the patterns), and P1, P2, P3 and P5 report nothing. On three
private repositories that use rule files (20 rule files, 36 `paths` patterns): no P finding; every
pattern matches a tracked file.

S13 on the same sample with `preset:strict`: 136 of the 1695 `SKILL.md` files in 8 repositories are
estimated over 5,000 tokens (from 5,015 to 17,997, median 6,068); 92 of them are in one repository.
The estimate was not compared with a tokenizer.

## H1 to H9 hooks

Why: Claude Code reads hooks from the `hooks` key of its settings files, and a hook it cannot load
does not run, usually without a sign during the session: Claude Code reports it at startup or in
`claude doctor` and goes on without it
([settings](https://code.claude.com/docs/en/settings), "Fix a broken settings file"). Files:
`[discover] hooks_globs`, default `**/.claude/settings.json` and `**/.claude/settings.local.json`
(Claude Code reads `.claude/settings.json` from the directory a session starts in, so a nested project
directory has its own; `settings.local.json` is usually git-ignored and is then reached only with
`--no-git`). `extend_hooks_globs` adds to the list; `hooks_globs = []` turns the family off. Only the H
rules run on these files.

| Id | Finding | Source | What Claude Code does (`claude doctor`, 2.1.318) |
|---|---|---|---|
| H1 | the file is not valid JSON (reported at the error's line), or its top-level value is not an object | settings, "Fix a broken settings file": "invalid JSON" is a Settings Error | does not apply the file ("Invalid or malformed JSON") |
| H2 | a key of `hooks` is not a documented event name (names are case-sensitive) | [hooks reference](https://code.claude.com/docs/en/hooks), "Hook lifecycle": 34 events | ignores that event's hooks ("Unknown hook event … was ignored") |
| H3 | `hooks` is not an object; an event's value is not an array; a matcher group is not an object, has no `hooks` array, or has a `matcher` that is not a string; a handler is not an object | settings reference, `hooks`: "object keyed by hook event; each value is an array of `{ "matcher", "hooks" }` groups" | ignores that level |
| H4 | a handler has no `type`, or one other than `command`, `http`, `mcp_tool`, `prompt`, `agent` | hooks reference, "Common fields": `type` required | ignores the handler |
| H5 | a handler lacks a field its type marks required, or has it as a non-string: `command` (command), `url` (http), `server` and `tool` (mcp_tool), `prompt` (prompt, agent) | hooks reference, "Hook handler fields" tables | ignores the handler |
| H6 | a command hook's `command` is empty or blank | hooks reference, `command`: "Shell command to execute" | loads it without a warning; it runs no program |
| H7 | a command runs a script under the project directory (after `$CLAUDE_PROJECT_DIR` or another spelling in `[shared.hooks] project_dir`; in exec form only after `${CLAUDE_PROJECT_DIR}`) that is neither tracked nor on disk | hooks reference, "Reference scripts by path"; "when the script path doesn't exist or isn't executable, the shell exits with a code like 127 [...] a hook that can't start is a non-blocking error" | the hook does not run and the action goes ahead (measured by running a headless session on 2.1.323, which printed nothing about it) |
| H8 | such a script is the program of one of the command's simple commands, so it is run directly, and the file has no execute permission | the same sentences | the same (measured the same way); through an interpreter (`bash "$CLAUDE_PROJECT_DIR"/x.sh`) it runs |
| H9 | a top-level key of the file is in `[rules.H9] keys`: a key that works in another place (`defaultMode`, `deny`, `disallowedTools`, `mcpServers`), in a file named `settings.json` or `settings.local.json` | [settings reference](https://code.claude.com/docs/en/settings-reference): none of them is a top-level setting; `defaultMode` and `deny` are keys of `permissions`, and project MCP servers are read from `.mcp.json` | ignores the key without a warning (measured on 2.1.325; `claude doctor` says nothing) |

Under `PreToolUse` and `PermissionRequest`, an H3 to H5 failure is wider: `claude doctor` says such a
hook "may be what guards the permissions declared beside it, so nothing it sits in is applied until the
entry is fixed or removed", and the message says so. An unknown event (H2) is not checked further.

Readings:

- JSON is read as Claude Code reads it (measured): a leading UTF-8 byte order mark is accepted, an
  empty or blank file is no settings, and `NaN`, `Infinity`, comments and trailing commas are invalid
  (JavaScript's `JSON.parse` rejects them). A file nested too deeply for Python's parser is H1 with a
  message that it was not checked.
- Positions are JSON paths in the form `claude doctor` prints (`hooks.PreToolUse.0.hooks.1`); the line
  is the whole file except for H1's syntax error.
- H7 and H8 judge only the script a command runs: the program of one of its simple commands (after
  `VAR=value` words, shell keywords such as `if` and `then`, and `exec`, `command`, `nohup`, `time`,
  `env`), or the first word that is not a flag after `bash`, `sh`, `zsh`, `dash`, `ksh`, `python`,
  `python3`, `node`, `bun`, `deno`, `ruby`, `perl`, `pwsh`, `source` or `.`, unless a flag before it
  makes the argument code or a module (a short flag holding `c`, `e`, `m` or `p` such as `-c`, `-lc`
  or `-pe`, `--eval`, `--print`, `-Command`, a bare `-`; after a shell only a flag holding `c` or `s`, so
  `bash -e script` is read). A program that is itself a script under the project directory and
  named like an interpreter (`"$CLAUDE_PROJECT_DIR"/.venv/bin/python`) is read both ways. The text of a here-document is not read. Arguments of other programs, redirection targets and files the command
  creates are not judged, and neither is a script the same command tests first
  (`[ -x "$CLAUDE_PROJECT_DIR"/opt.sh ] && "$CLAUDE_PROJECT_DIR"/opt.sh`). H8 is for the program
  position only. The script's word must be a project-directory spelling, then `/`, then the path:
  `"$CLAUDE_PROJECT_DIR"/.claude/hooks/x.sh`, with the quotes anywhere a shell allows them (a quoted
  path may hold spaces). A spelling in single quotes or after a backslash is not expanded by the
  shell and is not read. The project directory is the one that holds the settings file's `.claude`
  folder. A path with a shell expansion of its own (`$NAME`, `*`, `~`, backticks) or a backslash
  inside quotes, a relative path (it depends on
  the directory the hook runs in), a path outside the repository and any other variable are not
  judged. A repository whose hooks spell the project
  directory another way lists that spelling: `[shared.hooks] project_dir = ["${APP_ROOT:-$HOME/app}"]`
  replaces the default two. A file that exists on disk but is not tracked counts as there: a script a
  setup step generates is reported only where it has not been generated, such as a fresh clone in CI.
  H8 looks at the file on disk and is skipped on Windows, which has no execute permission.
- Exec form: a hook with an `args` list runs without a shell (hooks reference, "Exec form and shell
  form"; measured on 2.1.325). `command` is then the program exactly as written, not split into
  words, and each element of `args` is one argument, so H7 and H8 read the whole `command` as the
  program and, after an interpreter, the first element of `args` that is not a flag; the finding
  names the element (`hooks.Stop.0.hooks.1.args.0`). A wrapper program (`env`, `nohup`, `time`,
  by name or path) is followed into `args`; words only a shell understands (`exec`, `source`,
  `if`) are not programs there. Only
  `${CLAUDE_PROJECT_DIR}` is substituted there: `$CLAUDE_PROJECT_DIR` without braces and the
  spellings of `[shared.hooks] project_dir` stay literal text and name no script. An empty `args`
  list is still exec form. A hook whose `args` is not a list of strings (`null`, a string, a
  list holding a number) is not read: Claude Code ignores the hook ("Invalid command hook", measured).
- H9, measured on 2.1.325 in a temporary git repository: with `"defaultMode": "acceptEdits"` at the
  top level a headless session starts in the mode it had without the file, and with the key under
  `permissions` in `acceptEdits`; a top-level `"deny": ["Read"]` and `"disallowedTools": ["Read"]`
  leave Read available, `permissions.deny` removes it; a server under a top-level `mcpServers` is
  in neither the session nor `claude mcp list`. `allow`, `ask` and `allowedTools` are not in the
  table although the settings reference has no such top-level key: a headless session applies no
  allow rule of an untrusted project, so what they do there could not be measured. The table is
  not a list of unknown keys: a key Claude Code does not know (`_comment`, a typo) is not
  reported. A repository adds keys with `[rules.H9.keys]` (`name = "where it belongs"`), which
  join the shipped ones, and drops shipped ones with `[rules.H9] ignore = ["mcpServers"]` (a name that is not in the table is a configuration error). A file
  a repository adds to `hooks_globs` under another name is not read by H9. On the second sample,
  61 settings files: 3 findings in 3 repositories (`defaultMode` twice, `mcpServers`).
- Not checked: the types of optional fields (`timeout`, `async`, `args`, `if` and the rest; Claude Code
  drops a handler whose optional field has the wrong type, but following every optional field is a
  key table that changes with each Claude Code release), whether an http hook's `url` is a URL Claude
  Code accepts (it ignores the hook when not, an empty `url` included; URL parsing is not a required-field
  check), empty `prompt`, `server` or `tool` (Claude Code loads them), settings keys other than H9's, `matcher`
  syntax, and hooks in plugin `hooks/hooks.json`, skill or subagent frontmatter.

Per-line directives cannot name H ids (JSON has no comments); use an allowlist entry or an override.

Keeping current: the event names (H2), handler types (H4) and required fields (H5) are those of the
hooks reference as re-read on 2026-12-06 (originally 2026-11-06, Claude Code 2.1.318), and Claude Code adds events in minor releases. They
are re-read before every minor release of this tool (docs/versioning.md), and a finding on a name the
current hooks reference documents is a bug fixed in a patch release.

Measured: objective, so no false-positive rate. On the 22-repository sample of docs/field-report.md
(2026-11-06), the default globs find 5 settings files in 4 repositories, all valid, with H findings
in none; R, C and S findings are the same as before the H rules.

H7 and H8 on a second sample (2026-11-14): the 60 public repositories with the most stars among
those a code search finds with a `.claude/agents/` directory or hooks in `.claude/settings.json` (30
of each). 39 have hooks, with 205 command hooks; 109 of the commands name a path in the repository,
whatever the spelling.
H7 reports 8, all in one repository whose hook scripts are git-ignored and generated by its setup
step (true on a fresh clone, by design there); H8 reports none.

## A1 to A7 subagent files

Why: a Markdown file under `.claude/agents/` defines a subagent Claude can delegate to
([subagents](https://code.claude.com/docs/en/sub-agents)). A file Claude Code cannot read as one is
not an error anywhere: the subagent is missing from the list Claude chooses from, and the author
sees nothing. Files: `[discover] agents_globs`, default `**/.claude/agents/**/*.md` (Claude Code
reads subdirectories too; a file named `*.local.md` is found only through a glob that names it, as
for instruction files); `extend_agents_globs` adds to the list for a repository that keeps its
subagent files elsewhere and links them in, and `agents_globs = []` turns the family off. Only the A
rules run on these files.

| Id | Finding | What Claude Code does (measured, 2.1.323; A6: 2.1.325) |
|---|---|---|
| A1 | the frontmatter is not valid YAML even after Claude Code's second attempt, has no closing `---`, or is not a mapping | does not load the subagent |
| A2 | the file has no frontmatter and does not match `[rules.A2] ignore` (default `**/README.md`) | does not load it |
| A3 | `name` is missing, empty or not a string (`name: 123`); or it starts with `-`, contains `:` or is longer than 256 characters | does not load it (the last three: documented, not measured here) |
| A4 | `description` is missing, empty or not a string | does not load it |
| A5 | an earlier file (in path order) of the same agents directory has the same `name` | loads only one of the two |
| A6 | in a file A1 to A4 accept, an entry of `tools` names a tool that is in neither `[shared.agents] tools` nor `extend_tools` (names are case-sensitive) | drops the entry without a warning and runs the subagent without that tool; when no entry is left, refuses to start the subagent (measured, 2.1.325) |
| A7 | in such a file, an entry of `disallowedTools` names a tool that is in neither list | the entry denies nothing: `disallowedTools: bash, write` leaves the subagent Bash and Write (measured, 2.1.325) |

Measured in a temporary git repository: one subagent file per case, and a headless session asked
which subagent types it has, twice with the same answer. The subagents page states the same cases
("Claude Code skips a file [...] without reporting it in the session") and that of two files with
one name "Claude Code loads only one of them, chosen by filesystem read order".

Readings:

- The frontmatter is read as Claude Code reads a rule file's (P1 to P5 above): when the YAML does
  not parse, `key: value` lines with a YAML special character are quoted and the block is parsed
  again. A one-line `description` with a colon in it (`Examples: user: hello`) is therefore fine;
  one that goes on over unindented lines is A1.
- A `name` with capitals or spaces loads and is not reported. Scalars follow YAML 1.2, as for P2.
- A file without frontmatter is not a subagent, so a `README.md` beside the subagent files is
  harmless; `ignore` lists the globs of such files. A `README.md` with frontmatter is a subagent to
  Claude Code and is checked like any other.
- A5 compares files of one agents directory: the `.claude/agents/` they are under, or their own
  directory for files found through another glob. Which of the two Claude Code keeps was not
  measured, and a subagent of the same name at user level or in a plugin is outside the repository.
- A6, measured on 2.1.325 by starting a session as each subagent (`claude --agent`) and reading
  the tools it was given, and by delegating to three of them: `tools: Read, LS, Context7, Bash`
  gives `Read` and `Bash`; `tools: read, bash` and `tools: Context7, LS` give nothing, and the
  Agent tool answers "would be spawned with zero tools — refusing [...] unrecognized [...]", which
  only the calling model sees. Neither the debug log nor `claude doctor` mentions a dropped entry.
  The subagents page says the same of a list where nothing resolves ("Claude Code usually refuses
  to launch the subagent"). An entry is read as its name before a `(` (`Bash(git status)`,
  `Agent(worker, researcher)`); `tools` may be a string or a YAML list, entries are separated by
  commas or white space (`tools: Read Bash` and a list item `"Read, Bash"` both give two tools,
  measured), and a flow list the second parse turns into a string (`[Read, Bash]`) resolves too.
  Never reported: `*`; `mcp__` names, which depend on the servers of the session; an entry whose
  name is not a word (`(x)`, which Claude Code drops; not measured further); and a `tools` that is
  not a string or a list, or a list item that is not a string (`null`, `true`: no tools in a
  `claude --agent` session, not measured as a delegated subagent). One finding names every unknown entry of the file.
- A6's names are `[shared.agents] tools`: the
  [tools reference](https://code.claude.com/docs/en/tools-reference) (re-read 2026-12-06; originally 2026-11-14) plus `Task`,
  `DesignSync` and `ReadMcpResourceDirTool`, which 2.1.325 accepts; a repository adds its own names
  with `extend_tools`, which keeps the shipped list and its updates. A tool of the reference that a
  subagent cannot get (the page lists them) still counts as known. Keeping current: the list is
  re-read with the H rules' sources before every minor release; a finding on a tool the current
  tools reference documents is a bug. `LS`, `MultiEdit`, `BashOutput`, `KillShell` and
  `SlashCommand`, tools of earlier versions, are dropped by 2.1.325 and reported.
- A7 reads `disallowedTools` as A6 reads `tools`, with the same names (`[shared.agents]`) and the
  same entries left alone. An entry with a specifier removes the whole tool
  (`disallowedTools: Bash(git push *)` leaves no Bash: measured, and stated on the subagents page). An unknown name beside known ones is still reported: it was meant to take a tool away.
  The 29 files of the second sample that have `disallowedTools` hold no unknown name.
- Not checked: `model` and the other optional fields.

Per-line directives cannot name A ids (docs/design.md, File families); use an allowlist entry or an
override.

Measured: objective, so no false-positive rate. On the second sample above, 36 repositories have
390 subagent files. A1 reports 9 files in 2 repositories: 8 are subagents whose `description` runs
on over unindented lines, none of which Claude Code loads, and 1 is a template with placeholders.
A2 reports 17 files in 3 repositories: 9 are the whole subagent set of one repository, written as
plain Markdown, 7 are test fixtures and 1 is a reference document in a subdirectory. A3, A4 and A5
report nothing. 19 files in 8 repositories have a `description` that is not valid YAML and is read
on the second attempt, and 16 have a `name` with capitals or spaces; neither is reported.
A6: 206 of the files have `tools`; it reports 12 files in 5 repositories, all of them names of
tools that no longer exist (`LS` 8 times, `MultiEdit` 7) or never did (`Context7`). Each of these
subagents still starts, without the tool its author listed.

## M1 to M4 .mcp.json

Why: a project's `.mcp.json` is how a team shares MCP servers, and Claude Code skips a server it
cannot read, or the whole file, reporting it only in `claude mcp list` and `/mcp`
([MCP](https://code.claude.com/docs/en/mcp), "Project scope", "Configuration warnings"). Files:
`[discover] mcp_globs`, default `.mcp.json` at the repository root only: Claude Code reads project MCP
servers from there, and a plugin's `.mcp.json` has another format (servers at the top level, no
`mcpServers` key), so adding plugin paths with `extend_mcp_globs` reports M2 on each.
`mcp_globs = []` turns the family off. Only the M rules run on these files.

| Id | Finding | Source | What Claude Code does (`claude mcp list`, 2.1.318) |
|---|---|---|---|
| M1 | the file is not valid JSON (reported at the error's line), or its top-level value is not an object | MCP, "Project scope": the file's format | loads no server from it ("MCP config is not a valid JSON") |
| M2 | no `mcpServers` object: missing, another type, or servers under `servers` (VS Code's format) | [debug your config](https://code.claude.com/docs/en/debug-your-config): servers under `servers` "never load" | loads no server from the file |
| M3 | a server entry is not an object, or its `type` is not `stdio`, `http`, `streamable-http`, `sse` or `ws`; `"sdk"` is named separately | MCP, "Add a remote WebSocket server" and the transports; `"sdk"`: "Claude Code skips a `"type": "sdk"` entry in `.mcp.json`" | skips the server |
| M4 | a stdio server (no `type`, or `"stdio"`) has no non-empty string `command`, or a remote server has no string `url`; an entry with a `url` and no `type` says to add one | MCP: "A JSON entry that has a `url` but no `type` is a configuration error"; the required fields are what `claude mcp list` reports | skips the server ("command: expected string", "Command cannot be empty", "url: expected string") |

Readings:

- JSON is read as for H1. Positions are JSON paths (`mcpServers.<name>`).
- M4's required fields are measured, not stated in the MCP docs, which show them in every example.
- Keeping current: the server types (M3) and required fields (M4) are re-read with the H rules' sources
  before every minor release; a finding on a type the current MCP page documents is a bug.
- Not checked: optional fields and their types (`args`, `env`, `headers`, `timeout` and the rest),
  blank values Claude Code only warns about (a `command` of spaces, an empty `url`), reserved server
  names, unset `${VAR}` references, and `.mcp.json` files in plugins.

Measured: objective, so no false-positive rate. On the 22-repository sample (2026-11-06), the default
glob finds 2 root `.mcp.json` files, both valid, with M findings in none; a third `.mcp.json` in the
sample sits in a plugin directory, in the plugin format, and is not matched.

## D1 to D4 reference docs

Why: repositories often store reference documents (such as module specs or API guides) outside
`AGENTS.md` so coding agents load them on demand. When one grows past an editor or read tool's single-read
budget (for example a ~46 KiB / 800-line read limit or a 2,000-character line truncation), agents either
need multiple paged reads or miss the tail of a long bullet line, and broken relative links send them to
nonexistent files.

Files: `[discover] docs_globs`, empty (`[]`) by default so repositories opt in (`extend_docs_globs`
adds paths across `extends`). Only the D rules run on files discovered only through `docs_globs`. Each
size rule (`D1`–`D3`) also accepts optional per-glob `limits` tables (first matching glob wins).

| Id | Alias | Checks | Default limit | Finding line |
|---|---|---|---|---|
| D1 | `doc-bytes` | UTF-8 bytes per file (`max_bytes`, `limits`) | `45000` | `0` |
| D2 | `doc-lines` | lines per file (`max_lines`, `limits`) | `800` | `0` |
| D3 | `doc-line-chars` | characters per line (`max_chars`, `limits`) | `1500` | `lineno` |
| D4 | `doc-links` | relative Markdown links target tracked files or dirs | — | `lineno` |

Default level: `error` in `preset:default`.

Measured: verified against real split specs and high-frequency convention guides (0 false positives once split below limits and links resolve).

## X1 to X4 Codex config

Why: Codex silently fails to load bootstrap configuration or skips invalid MCP/skill entries when `.codex/config.toml` has syntax errors or wrong field types. Verified against `codex-cli 0.167.0` (`codex mcp list --json` / `codex doctor`): `codex` rejects invalid TOML, non-integer `project_doc_max_bytes`, `mcp_servers` without `command`/`url`, non-string `args`, non-table `env`, non-bool `skills.bundled.enabled`, and `[[skills.config]]` entries missing boolean `enabled` (unknown top-level keys and missing `skills.config[].path` exit 0 in `codex 0.167.0`).

Files: `[discover] codex_globs` (default `**/.codex/config.toml`). Only X rules run on these files.

| Id | Alias | Checks |
|---|---|---|
| X1 | `codex-toml` | valid TOML |
| X2 | `codex-project-doc` | `project_doc_max_bytes` (positive int) and `project_doc_fallback_filenames` (list of non-empty strings) |
| X3 | `codex-mcp-servers` | each `mcp_servers.<name>` table sets non-empty `command` or `url`, plus valid `args`/`env` types |
| X4 | `codex-skills` | `skills.bundled.enabled` (bool) and `skills.config` entries (required bool `enabled`, optional string `path`) |

Measured (2026-12-07): 20 public Codex repositories (`.codex/config.toml` / `AGENTS.override.md`): 0 findings (0 false positives) on `X1`–`X4` across 10 parsed `.codex/config.toml` files.

## G1 to G5 Antigravity

Why: Antigravity's plugin and hook loaders skip an entire `hooks.json` or MCP server on malformed JSON, wrong handler shape (flat vs matcher-grouped), unsupported hook `type`, or missing handler/server fields (`agy 1.5.25` `agy plugin validate --strict --json`, which shows `"type": "prompt"` IS supported and requires `'prompt'`, while `"type": "http"` causes the whole file to be skipped—even though older docs omit prompt support).

Files: `[discover] agy_hooks_globs` (`**/.agents/hooks.json`, `**/.agent/hooks.json`) and
`agy_mcp_globs` (`**/.agents/mcp_config.json`, `**/.agents/plugins/*/mcp_config.json`). Antigravity
rule files (`**/.agents/rules/*.md`) are capped at `24,000` bytes under `R1a` in `preset:default`, and
`GEMINI.md` at `24,000` bytes in `preset:strict`.

| Id | Alias | Checks |
|---|---|---|
| G1 | `agy-hooks-json` | `hooks.json` is valid JSON and an object |
| G2 | `agy-hooks-events` | entries use documented events (`SessionStart`, `PreToolUse`, `PostToolUse`, `PreInvocation`, `PostInvocation`, `Stop`) and bool `enabled` |
| G3 | `agy-hooks-handlers` | handlers match flat vs grouped structure and `type` (`"command"` requires `command`; `"prompt"` requires `prompt`) |
| G4 | `agy-mcp-json` | `mcp_config.json` is valid JSON with an `mcpServers` object |
| G5 | `agy-mcp-servers` | each `mcpServers.<name>` sets `command`, `url`, or `serverUrl`, plus valid `args`/`env` |

Measured (2026-12-07): 30 public `.agents/`/`GEMINI.md` repositories: 8 `.agents/hooks.json` files (7 clean, 1 with 3 real `G3` errors where flat events wrapped `hooks: [...]`, confirmed identical 3 errors by `agy 1.5.25 plugin validate`); 7 `mcp_config.json` files (0 findings, 0 false positives).

## Rule ids for other files

Rules for other file types get an id prefix per family, so ids stay unique as checks are added: `S` for
`SKILL.md`, `H` for Claude Code hooks, `M` for `.mcp.json`, `A` for subagent files, `P` for
`.claude/rules/` frontmatter, `D` for reference documents, `X` for Codex configs and `G` for
Antigravity hooks/MCP configs. `R` and `C` stay with instruction files, and `E` is reserved for input
errors such as `E0`.

# ADR 0010: Remove R4b narrative words

Status: accepted. Implemented in 0.12.0. Amends ADR 0005.

## Context

R4b (`narrative-words`) matches a fixed list: "no longer", "currently", "temporarily", "目前",
"原本", and similar terms. The same words occur in history narration ("the commit used to need
approval") and in valid current rules ("raise premises that no longer hold", "the current branch is
dev"). Distinguishing those meanings requires semantics; a word list cannot reach zero false positives.

The linter must remain deterministic and use only the Python standard library, so adding an LLM is not
an option. `docs/field-report.md` reports that heuristic rules were wrong 76% to 100% of the time in its
sample. One consumer disabled R4b in every rule file because it had never produced a true positive; its
two remaining findings were false positives. R4a is not part of this decision: whether a
date or issue number is a citation or stale state is a separate question, and its measured sample was
counted together with R4b.

## Decision

Remove R4b from the implementation, rule registry, presets and effective configuration.
The retired R4 (`rot`) ids stay a configuration error, now naming R4a only. R4b and `narrative-words` join the retired ids: in a config table, an override, an
allowlist entry or a per-line directive they fail with a message saying R4b was removed in 0.12.0 and to
delete the entry; the old `narrative_level` and `narrative_words` keys under R4a do the same. This follows
the 0.7.0 split (ADR 0005) and is removed at 1.0 with the other migration aids.

## Consequences

- `config --format json` and `--list-rules` no longer include R4b. `preset:strict` enables R4a only.
- A config that still names R4b exits 2 until the entry is deleted; a directive naming it is a `disable` error.
- R4 and `rot` stay retired (a configuration error naming R4a); R4b and `narrative-words` fail with the removal message.
- The rule-id change is listed under `Changed (breaking)` before 1.0, as required by
  `docs/versioning.md`.

## Alternatives

- Shrink the word list or add exceptions: this can reduce false positives, but cannot distinguish all
  narrative and current-rule uses of the same words.
- Ignore old R4b entries with a warning instead of failing: dropping an entry renumbers the remaining
  allowlist entries and overrides, so later messages point at the wrong entry and `--fix` cannot match
  entries to the file; the retired-id error is the pattern the 0.7.0 split already uses.
- Keep R4b off by default and available only in `preset:strict`: this still ships a check known to be
  wrong, and one consumer already disabled it across all its rule files.
- Add semantic classification: it would violate the deterministic, standard-library-only constraint
  and still cannot guarantee zero false positives.

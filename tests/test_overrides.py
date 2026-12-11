"""`[[overrides]]`: permanent path scopes that change rule levels (docs/adr/0004 decision 3, docs/adr/0006)."""
import json
import tomllib
import unittest
from importlib import resources

import helpers

OVER_BODY = "x\n" * 201
OVER_FILES = {"AGENTS.md": "ok\n", "pkg/AGENTS.md": OVER_BODY, "docs/zh/AGENTS.md": OVER_BODY}
DATED_FILES = {"AGENTS.md": "Done 2026-10-31.\n", "docs/zh/AGENTS.md": "Done 2026-10-31.\n"}
DEFAULT = '[rules.R1b]\nlevel = "error"\n'
OFF_DOCS = '[[overrides]]\npaths = ["docs/**"]\nrules = {{ {rules} }}\nreason = "translations"\n'


def run(files, *args):
    return helpers.run_new(helpers.make_repo(files), "--today", "2026-06-01", *args)


def config_json(toml):
    root = helpers.make_repo({"AGENTS.md": "ok\n", ".agentfile-lint.toml": toml})
    return helpers.run_new(root, "config", "--today", "2026-06-01")


def r1b(lines):
    return [line for line in lines if ": R1b: " in line]


def r4a(lines):
    return [line for line in lines if ": R4a: " in line]


class ScopeTest(unittest.TestCase):
    def test_baseline_reports_both(self):
        r = run({**OVER_FILES, ".agentfile-lint.toml": DEFAULT})
        _, errors = helpers.by_severity(r)
        paths = {line.split(":")[0] for line in r1b(errors)}
        self.assertEqual(paths, {"pkg/AGENTS.md", "docs/zh/AGENTS.md"}, r.stdout)

    def test_off_silences_the_path_and_keeps_the_original(self):
        r = run({**OVER_FILES, ".agentfile-lint.toml": DEFAULT + OFF_DOCS.format(rules='file-lines = "off"')})
        _, errors = helpers.by_severity(r)
        found = r1b(errors)
        self.assertFalse([line for line in found if line.startswith("docs/")], r.stdout)
        self.assertTrue([line for line in found if line.startswith("pkg/AGENTS.md")], r.stdout)

    def test_warn_override_is_rejected(self):
        r = run({**OVER_FILES, ".agentfile-lint.toml": DEFAULT + OFF_DOCS.format(rules='R1b = "warn"')})
        self.assertEqual(r.returncode, 2)
        self.assertIn("0.15.0", r.stderr)

    def test_off_wins_regardless_of_order(self):
        raise_rule = '[[overrides]]\npaths = ["docs/**"]\nrules = { R1b = "error" }\nraise = true\nreason = "a"\n'
        off = '[[overrides]]\npaths = ["docs/zh/*"]\nrules = { file-lines = "off" }\nreason = "b"\n'
        for toml in (DEFAULT + raise_rule + off, DEFAULT + off + raise_rule):
            r = run({**OVER_FILES, ".agentfile-lint.toml": toml})
            _, errors = helpers.by_severity(r)
            self.assertFalse([line for line in r1b(errors) if line.startswith("docs/")], (toml, r.stdout))

    def test_allowlist_entry_on_an_overridden_path_is_no_longer_needed(self):
        entry = ('[[allowlist.entries]]\nrule = "R1b"\npath = "docs/zh/AGENTS.md"\ncount = 1\nreason = "r"\n'
                 'expires = 2026-07-01\n')
        r = run({**OVER_FILES, ".agentfile-lint.toml": DEFAULT + OFF_DOCS.format(rules='R1b = "off"') + entry})
        self.assertIn("docs/zh/AGENTS.md: error: allowlist: entry for R1b is no longer needed", r.stdout)
        self.assertEqual(r.returncode, 1)


class ValidationTest(unittest.TestCase):
    def assert_config_error(self, toml, *needles):
        r = config_json(toml)
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertNotIn("Traceback", r.stderr)
        for needle in needles:
            self.assertIn(needle, r.stderr)

    def test_error_level_fails(self):
        self.assert_config_error(OFF_DOCS.format(rules='R5a = "error"'), "overrides[0].rules.R5a")

    def test_missing_reason_fails(self):
        self.assert_config_error('[[overrides]]\npaths = ["docs/**"]\nrules = { R5a = "off" }\n', "overrides[0]", "reason")

    def test_unknown_key_fails(self):
        self.assert_config_error(OFF_DOCS.format(rules='R5a = "off"') + 'expires = 2026-07-01\n', "expires")

    def test_unknown_rule_fails(self):
        self.assert_config_error(OFF_DOCS.format(rules='R99 = "off"'), "R99")

    def test_pseudo_rules_cannot_be_overridden(self):
        self.assert_config_error(OFF_DOCS.format(rules='E0 = "off"'), "E0")
        self.assert_config_error(OFF_DOCS.format(rules='allowlist = "off"'), "allowlist")

    def test_empty_paths_or_rules_fail(self):
        self.assert_config_error('[[overrides]]\npaths = []\nrules = { R5a = "off" }\nreason = "r"\n', "paths")
        self.assert_config_error('[[overrides]]\npaths = ["docs/**"]\nrules = {}\nreason = "r"\n', "rules")

    def test_id_and_alias_in_one_entry_fail(self):
        self.assert_config_error(OFF_DOCS.format(rules='R5a = "off", ancestor-duplicates = "off"'), "R5a", "ancestor-duplicates")

    def test_alias_resolves_in_effective_config(self):
        r = config_json(OFF_DOCS.format(rules='ancestor-duplicates = "off"'))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["overrides"],
                         [{"paths": ["docs/**"], "rules": {"R5a": "off"}, "reason": "translations"}])

    def test_shipped_presets_carry_no_overrides(self):
        presets = resources.files("agentfile_lint") / "presets"
        names = [p.name for p in presets.iterdir() if p.name.endswith(".toml")]
        self.assertIn("default.toml", names)
        for name in names:
            self.assertNotIn("overrides", tomllib.loads((presets / name).read_text(encoding="utf-8")), name)


class StaleGlobTest(unittest.TestCase):
    TOML = '[rules.R1b]\nlevel = "error"\n[[overrides]]\npaths = ["docs/**", "gone/**"]\nrules = { R1b = "off" }\nreason = "r"\n'

    def test_unmatched_glob_errors(self):
        r = run({**OVER_FILES, ".agentfile-lint.toml": self.TOML})
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(
            ".agentfile-lint.toml: error: allowlist: overrides[0]: glob 'gone/**' matches no analyzed "
            "file; remove it\n",
            r.stdout,
        )

    def test_index_counts_within_the_file(self):
        first = '[[overrides]]\npaths = ["docs/**"]\nrules = { R1b = "off" }\nreason = "r"\n'
        r = run({**OVER_FILES, ".agentfile-lint.toml": first + self.TOML.replace('"docs/**", ', "")})
        self.assertIn("overrides[1]: glob 'gone/**'", r.stdout)

    def test_inherited_entries_are_checked_on_the_file_that_wrote_them(self):
        r = run({**OVER_FILES, ".agentfile-lint.toml": 'extends = ["shared.toml"]\n', "shared.toml": self.TOML})
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn(
            "shared.toml: error: allowlist: overrides[0] (inherited through extends): glob 'gone/**' matches no "
            "analyzed file; remove it there, or unset it in the config that extends it\n",
            r.stdout,
        )

    def test_unset_removes_the_inherited_glob(self):
        own = '[[overrides]]\nunset = ["gone/**"]\nreason = "no gone/ here"\n'
        r = run({**OVER_FILES, ".agentfile-lint.toml": 'extends = ["shared.toml"]\n[rules.R1b]\nlevel = "error"\n' + own,
                 "shared.toml": 'extends = []\n' + self.TOML})
        self.assertEqual(r.returncode, 1, r.stderr)  # pkg/AGENTS.md still fails R1b
        self.assertNotIn("allowlist", r.stdout)  # no stale glob error
        self.assertTrue(r1b(r.stdout.splitlines()), r.stdout)
        self.assertFalse([line for line in r.stdout.splitlines() if line.startswith("docs/")], r.stdout)

    def test_config_outside_repo_is_named_as_given(self):
        outside = helpers.make_repo({"lint.toml": self.TOML})
        r = run(OVER_FILES, "--config", str(outside / "lint.toml"))
        self.assertTrue(any(line.startswith(f"{outside / 'lint.toml'}: error: allowlist: overrides[0]") for line in r.stdout.splitlines()), r.stdout)

    def test_config_inside_repo_is_repo_relative(self):
        root = helpers.make_repo({**OVER_FILES, "ci/lint.toml": self.TOML})
        r = helpers.run_new(root, "--config", str(root / "ci" / "lint.toml"))
        self.assertTrue(any(line.startswith("ci/lint.toml: error: allowlist: overrides[0]") for line in r.stdout.splitlines()), r.stdout)


class ExtendsTest(unittest.TestCase):
    def test_overrides_concatenate(self):
        shared = '[[overrides]]\npaths = ["docs/**"]\nrules = { R5a = "off" }\nreason = "shared"\n'
        own = '[[overrides]]\npaths = ["examples/**"]\nrules = { R1b = "off" }\nreason = "own"\n'
        root = helpers.make_repo({"AGENTS.md": "ok\n", ".agentfile-lint.toml": 'extends = ["s.toml"]\n' + own,
                                  "s.toml": shared})
        r = helpers.run_new(root, "config")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([o["reason"] for o in json.loads(r.stdout)["overrides"]], ["shared", "own"])

    def test_inherited_override_applies(self):
        r = run({**OVER_FILES, ".agentfile-lint.toml": 'extends = ["preset:default", "s.toml"]\n',
                 "s.toml": 'extends = []\n' + OFF_DOCS.format(rules='R1b = "off"')})
        _, errors = helpers.by_severity(r)
        self.assertFalse([line for line in r1b(errors) if line.startswith("docs/")], r.stdout)


class RaiseTest(unittest.TestCase):
    """D18 (docs/adr/0006): `raise = true` raises a level, from `off` too; lowering wins over raising."""
    RAISE = '[[overrides]]\npaths = ["docs/**"]\nrules = { R4a = "error" }\nraise = true\nreason = "r"\n'

    def test_raise_turns_an_off_rule_on_for_the_path_only(self):
        r = run({**DATED_FILES, ".agentfile-lint.toml": self.RAISE})
        _, errors = helpers.by_severity(r)
        self.assertEqual([e.split(":")[0] for e in r4a(errors)], ["docs/zh/AGENTS.md"], r.stdout)
        self.assertEqual(r.returncode, 1)

    def test_without_raise_an_entry_cannot_raise(self):
        r = run({**DATED_FILES, ".agentfile-lint.toml": OFF_DOCS.format(rules='R4a = "error"')})
        self.assertEqual(r.returncode, 2)
        self.assertIn("overrides[0].rules.R4a", r.stderr)

    def test_lowering_wins_over_raising(self):
        off = '[[overrides]]\npaths = ["docs/zh/*"]\nrules = { R4a = "off" }\nreason = "b"\n'
        for toml in (self.RAISE + off, off + self.RAISE):
            r = run({**DATED_FILES, ".agentfile-lint.toml": toml})
            self.assertEqual((r.returncode, r.stdout), (0, ""), toml)

    def test_raise_shows_in_effective_config(self):
        r = config_json(self.RAISE)
        self.assertEqual(json.loads(r.stdout)["overrides"],
                         [{"paths": ["docs/**"], "rules": {"R4a": "error"}, "reason": "r", "raise": True}])


class NewKeyValidationTest(ValidationTest):
    def test_raise_must_be_a_bool(self):
        self.assert_config_error(OFF_DOCS.format(rules='R5a = "off"') + 'raise = "yes"\n', "overrides[0].raise")

    def test_raise_entry_cannot_lower_to_off(self):
        self.assert_config_error(OFF_DOCS.format(rules='R5a = "off"') + 'raise = true\n', "overrides[0].rules.R5a")

    def test_unset_must_be_a_list_with_a_reason(self):
        parent = {"s.toml": 'extends = []\n' + OFF_DOCS.format(rules='R5a = "off"')}
        for own, needle in (('unset = "docs/**"\nreason = "r"\n', "unset"), ('unset = ["docs/**"]\n', "reason"),
                            ('unset = ["docs/**"]\nreason = "r"\nrules = { R5a = "off" }\n', "rules"),
                            ('unset = ["nope/**"]\nreason = "r"\n', "'nope/**' is not a glob of any inherited override")):
            root = helpers.make_repo({"AGENTS.md": "ok\n", **parent,
                                      ".agentfile-lint.toml": 'extends = ["preset:default", "s.toml"]\n[[overrides]]\n' + own})
            r = helpers.run_new(root, "config")
            self.assertEqual(r.returncode, 2, own)
            self.assertIn(".agentfile-lint.toml: overrides[0]", r.stderr)
            self.assertIn(needle, r.stderr)

    def test_unset_of_every_glob_drops_the_entry(self):
        root = helpers.make_repo({"AGENTS.md": "ok\n", "s.toml": 'extends = []\n' + OFF_DOCS.format(rules='R5a = "off"'),
                                  ".agentfile-lint.toml": 'extends = ["preset:default", "s.toml"]\n[[overrides]]\nunset = ["docs/**"]\nreason = "r"\n'})
        r = helpers.run_new(root, "config")
        self.assertEqual(json.loads(r.stdout)["overrides"], [], r.stderr)


class ReviewFixesTest(unittest.TestCase):
    def test_inherited_stale_error_names_the_file_relative_to_its_parent(self):
        root = helpers.make_repo({
            **OVER_FILES, ".agentfile-lint.toml": 'extends = ["shared/base.toml"]\n',
            "shared/base.toml": 'extends = ["team.toml"]\n',
            "shared/team.toml": '[[overrides]]\npaths = ["gone/**"]\nrules = { R5a = "off" }\nreason = "r"\n',
        })
        r = helpers.run_new(root)
        self.assertIn("shared/team.toml: error: allowlist: overrides[0] (inherited", r.stdout)

    def test_diamond_unset_on_one_branch_keeps_the_other_branch_whatever_the_order(self):
        d = '[[overrides]]\npaths = ["docs/**", "pkg/**"]\nrules = { R5a = "off" }\nreason = "d"\n'
        b = 'extends = ["d.toml"]\n[[overrides]]\nunset = ["docs/**"]\nreason = "b"\n'
        for order in ('"b.toml", "c.toml"', '"c.toml", "b.toml"'):
            root = helpers.make_repo({**OVER_FILES, "d.toml": d, "b.toml": b, "c.toml": 'extends = ["d.toml"]\n',
                                      ".agentfile-lint.toml": f"extends = [{order}]\n"})
            r = helpers.run_new(root, "config")
            self.assertEqual([o["paths"] for o in json.loads(r.stdout)["overrides"]], [["docs/**", "pkg/**"]], order)

    def test_top_level_extend_globs_fails(self):
        r = config_json('extend_globs = ["GEMINI.md"]\n')
        self.assertEqual(r.returncode, 2)
        self.assertIn("extend_globs belongs in [discover]", r.stderr)

    def test_inherited_error_names_its_file(self):
        root = helpers.make_repo({"AGENTS.md": "ok\n", ".agentfile-lint.toml": 'extends = ["shared.toml"]\n',
                                  "shared.toml": '[[overrides]]\npaths = ["docs/**"]\nrules = { R5a = "off" }\n'})
        r = helpers.run_new(root)
        self.assertEqual(r.returncode, 2)
        self.assertIn("shared.toml: overrides[0]: missing key reason", r.stderr)

    def test_diamond_extends_counts_a_shared_override_once(self):
        shared = '[[overrides]]\npaths = ["docs/**"]\nrules = { R5a = "off" }\nreason = "shared"\n'
        root = helpers.make_repo({"AGENTS.md": "ok\n", ".agentfile-lint.toml": 'extends = ["a.toml", "b.toml"]\n',
                                  "a.toml": 'extends = ["s.toml"]\n', "b.toml": 'extends = ["s.toml"]\n', "s.toml": shared})
        r = helpers.run_new(root, "config")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(json.loads(r.stdout)["overrides"]), 1)


if __name__ == "__main__":
    unittest.main()

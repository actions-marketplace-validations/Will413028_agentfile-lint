import json
import unittest

import helpers
from agentfile_lint import config
import datetime

TODAY = datetime.date(2026, 6, 1)


def run(toml, *extra):
    root = helpers.make_repo({"AGENTS.md": "ok\n", ".agentfile-lint.toml": toml})
    return helpers.run_new(root, "--today", "2026-06-01", *extra)


LIMIT_100 = '[[rules.R1a.limits]]\nglob = "AGENTS.md"\nmax_bytes = 100\n'


class ConfigTest(unittest.TestCase):
    def test_no_config_uses_preset(self):
        root = helpers.make_repo({"AGENTS.md": "ok\n"})
        self.assertEqual(helpers.run_new(root).returncode, 0)

    def test_unknown_top_level_key_fails(self):
        r = run("bogus = 1\n")
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown key(s) bogus", r.stderr)

    def test_unknown_rule_key_fails(self):
        r = run("[rules.R1d]\nmax_char = 400\n")  # typo
        self.assertEqual(r.returncode, 2)
        self.assertIn("max_char", r.stderr)

    def test_unknown_rule_id_fails(self):
        r = run("[rules.R99]\nlevel = 'error'\n")
        self.assertEqual(r.returncode, 2)
        self.assertIn("R99", r.stderr)

    def test_removed_r4b_fails_wherever_an_id_is_accepted(self):
        for text in (
            "[rules.R4b]\nlevel = 'off'\n",
            "[[overrides]]\npaths = ['AGENTS.md']\nrules = { R4b = 'off' }\nreason = 'old'\n",
            "[[allowlist.entries]]\nrule = 'R4b'\npath = 'AGENTS.md'\ncount = 1\nreason = 'old'\nexpires = 2026-07-01\n",
        ):
            r = run(text)
            self.assertEqual(r.returncode, 2, text)
            self.assertIn("R4b (narrative-words) was removed in 0.12.0", r.stderr)
            self.assertIn("docs/adr/0010", r.stderr)

    def test_warn_level_is_rejected_with_0_15_message(self):
        r = run("[rules.R1d]\nlevel = 'warn'\n")
        self.assertEqual(r.returncode, 2)
        self.assertIn("0.15.0", r.stderr)

    def test_old_narrative_keys_under_r4a_name_the_removal(self):
        for key in ("narrative_level = 'off'", "narrative_words = []"):
            r = run(f"[rules.R4a]\n{key}\n")
            self.assertEqual(r.returncode, 2, key)
            self.assertIn("which 0.12.0 removed" if "level" in key else "removed in 0.12.0 with R4b", r.stderr)

    def test_unknown_tier_key_fails(self):
        r = run("[rules.R1a.max_bytes]\nroots = 5\n")
        self.assertEqual(r.returncode, 2)

    def test_unknown_allowlist_key_fails(self):
        r = run("[allowlist]\nmax_day = 5\n")
        self.assertEqual(r.returncode, 2)

    def test_bad_level_fails(self):
        r = run("[rules.R1a]\nlevel = 'fatal'\n")
        self.assertEqual(r.returncode, 2)

    def test_invalid_toml_fails(self):
        r = run("this is = = not toml")
        self.assertEqual(r.returncode, 2)

    def test_repo_override_changes_a_single_limit(self):
        root = helpers.make_repo({"AGENTS.md": "x\n" * 60, ".agentfile-lint.toml": LIMIT_100})
        r = helpers.run_new(root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("AGENTS.md: error: R1a: file is 120 bytes, limit 100", r.stdout)

    def test_levels_error_and_off(self):
        files = {"AGENTS.md": "y" * 600 + "\n"}
        err = helpers.make_repo({**files, ".agentfile-lint.toml": "[rules.R1d]\nlevel = 'error'\nmax_chars = 500\n"})
        r = helpers.run_new(err)
        self.assertEqual((r.returncode, r.stderr), (1, ""))
        self.assertIn("AGENTS.md:1: error: R1d: line is 600 characters, limit 500", r.stdout)
        off = helpers.make_repo({**files, ".agentfile-lint.toml": "[rules.R1d]\nlevel = 'off'\nmax_chars = 500\n"})
        r = helpers.run_new(off)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_extends_relative_file_and_cycle(self):
        root = helpers.make_repo({
            "AGENTS.md": "x\n" * 60,
            "base.toml": LIMIT_100,
            ".agentfile-lint.toml": "extends = ['preset:default', 'base.toml']\n",
        })
        self.assertEqual(helpers.run_new(root).returncode, 1)
        cyc = helpers.make_repo({"AGENTS.md": "ok\n", "a.toml": "extends = ['b.toml']\n", "b.toml": "extends = ['a.toml']\n"})
        r = helpers.run_new(cyc, "--config", "a.toml")
        self.assertEqual(r.returncode, 2)
        self.assertIn("cycle", r.stderr)

    def test_unknown_preset_fails(self):
        r = run("extends = ['preset:nope']\n")
        self.assertEqual(r.returncode, 2)

    def test_list_rules_shows_effective_levels(self):
        root = helpers.make_repo({"AGENTS.md": "ok\n", ".agentfile-lint.toml": "[rules.R1c]\nlevel = 'off'\n"})
        r = helpers.run_new(root, "--list-rules")
        self.assertEqual(r.returncode, 0)
        self.assertRegex(r.stdout, r"(?m)^R1c  off +path-bytes:")
        self.assertRegex(r.stdout, r"(?m)^R1a  error +file-bytes:")

    def test_legacy_config_name_fails_with_rename_hint(self):
        root = helpers.make_repo({"AGENTS.md": "ok\n", ".instruction-lint.toml": "[rules.R1]\nlevel = 'error'\n"})
        for args in ((), ("--list-rules",), ("config",), ("check-pins",)):
            r = helpers.run_new(root, *args)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn("rename it to .agentfile-lint.toml", r.stderr)

    def test_new_name_wins_over_legacy_name(self):
        root = helpers.make_repo({"AGENTS.md": "ok\n", ".instruction-lint.toml": "x = 1\n", ".agentfile-lint.toml": ""})
        self.assertEqual(helpers.run_new(root).returncode, 0)

    def test_bad_today_is_usage_error(self):
        root = helpers.make_repo({"AGENTS.md": "ok\n"})
        self.assertEqual(helpers.run_new(root, "--today", "yesterday").returncode, 2)

    def test_config_load_api(self):
        cfg = config.load(None, TODAY)
        self.assertEqual(cfg.rules["R1d"], {"level": "off"})  # no max_chars in the default: no line-length check
        self.assertEqual(cfg.rules["R1c"]["limits"][0]["max_bytes"], 32768)
        self.assertEqual(cfg.shared["duplicates"]["ancestor_pairs"], "same-name")

    def test_config_json_has_shared_and_every_id(self):
        import json
        r = helpers.run_new(helpers.make_repo({"AGENTS.md": "ok\n"}), "config", "--format", "json")
        doc = json.loads(r.stdout)
        agents = doc["shared"].pop("agents")
        self.assertEqual((sorted(agents), agents["extend_tools"], "Read" in agents["tools"]), (["extend_tools", "tools"], [], True))
        self.assertEqual(doc["shared"], {
            "size": {"excluded_blocks": []},
            "duplicates": {"ancestor_pairs": "same-name", "min_chars": 40, "ignore_headings": True, "ignore_patterns": [], "exclude": []},
            "hooks": {"project_dir": ["$CLAUDE_PROJECT_DIR", "${CLAUDE_PROJECT_DIR}"]},
        })
        self.assertEqual(list(doc["rules"]), sorted(["R1a", "R1b", "R1c", "R1d", "R1e", "R2", "R3a", "R3b", "R3c", "R4a", "R5a", "C1"]
                                                    + [f"S{i}" for i in range(1, 15)] + [f"H{i}" for i in range(1, 10)]
                                                    + [f"P{i}" for i in range(1, 6)] + [f"A{i}" for i in range(1, 8)]
                                                    + [f"M{i}" for i in range(1, 5)] + ["D1", "D2", "D3", "D4"]
                                                    + [f"X{i}" for i in range(1, 5)] + [f"G{i}" for i in range(1, 6)]))

    def test_shared_merges_key_by_key_through_extends(self):
        root = helpers.make_repo({
            "AGENTS.md": "ok\n", "base.toml": "extends = []\n[shared.duplicates]\nmin_chars = 10\n",
            ".agentfile-lint.toml": "extends = ['preset:strict', 'base.toml']\n",
        })
        import json
        doc = json.loads(helpers.run_new(root, "config").stdout)
        self.assertEqual((doc["shared"]["duplicates"]["min_chars"], doc["shared"]["duplicates"]["ancestor_pairs"]), (10, "any"))


def effective(files: dict[str, str], *args: str) -> dict:
    r = helpers.run_new(helpers.make_repo({"AGENTS.md": "ok\n", **files}), "config", "--format", "json", *args)
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


STRICT_IDS = ("R3b", "R4a", "C1")


class ExtendsDefaultAtRootTest(unittest.TestCase):
    """preset:default is applied once, at the root; every file it extends is a change on top (docs/design.md, Layers; docs/adr/0008).

    Before 0.9.0 each file without `extends` (a shipped preset or a shared file) applied the default
    again, so a later file reset what an earlier one set."""

    TEAM = "[rules.R1b]\nlevel = 'error'\n"

    def test_a_shared_file_after_a_preset_keeps_the_preset(self):
        for team in (self.TEAM, "extends = ['preset:default']\n" + self.TEAM):
            with self.subTest(team=team):
                doc = effective({"team.toml": team, ".agentfile-lint.toml": "extends = ['preset:strict', 'team.toml']\n"})
                self.assertEqual([doc["rules"][i]["level"] for i in STRICT_IDS], ["error"] * len(STRICT_IDS))
                self.assertEqual(doc["rules"]["R1b"]["level"], "error")
                self.assertEqual(doc["shared"]["duplicates"]["ancestor_pairs"], "any")

    def test_two_shipped_presets_combine_in_either_order(self):
        for order in ("'preset:strict', 'preset:agentskills'", "'preset:agentskills', 'preset:strict'"):
            with self.subTest(order=order):
                doc = effective({".agentfile-lint.toml": f"extends = [{order}]\n"})
                self.assertEqual(doc["rules"]["S11"]["level"], "error")

    def test_a_later_file_does_not_reset_keys_an_earlier_one_set(self):
        base = "[discover]\nglobs = ['AGENTS.md']\n[allowlist]\nmax_entries = 30\n"
        doc = effective({"base.toml": base, "team.toml": self.TEAM,
                         ".agentfile-lint.toml": "extends = ['base.toml', 'team.toml']\n"})
        self.assertEqual(doc["discover"]["globs"], ["AGENTS.md"])
        self.assertEqual(doc["allowlist"]["max_entries"], 30)

    def test_later_entries_still_win(self):
        doc = effective({"off.toml": "[rules.R4a]\nlevel = 'off'\n",
                         ".agentfile-lint.toml": "extends = ['preset:strict', 'off.toml']\n"})
        self.assertEqual(doc["rules"]["R4a"]["level"], "off")

    def test_any_config_loads_alone_on_the_default(self):
        # A shared file given with --config, and a root that writes `extends = []`, both get the default.
        for name, text in (("team.toml", self.TEAM), ("empty.toml", "extends = []\n" + self.TEAM)):
            with self.subTest(name=name):
                doc = effective({name: text}, "--config", name)
                self.assertEqual(doc["rules"]["R1b"]["level"], "error")
                self.assertEqual(doc["rules"]["R1c"]["level"], "error")


if __name__ == "__main__":
    unittest.main()

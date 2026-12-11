"""One line definition for every rule: only LF, CRLF and a lone CR end a line, as `grep -n` and
editors count them; form feed and U+2028 do not. R1b's count and every reported line number use it.
`config --format json` prints Config.rules, the one source of each id's effective table."""
import json
import unittest
from unittest import mock

import helpers

from agentfile_lint import config as config_mod
from agentfile_lint.rules import _text, rot

CFG = ".agentfile-lint.toml"
# Lines by LF / CRLF / CR: 1 "a\x0cb c", 2 "d", 3 "the long line ... ZZWORD", 4 "e"
# (str.splitlines would see 7 lines: it also breaks at \x0c and U+2028).
TEXT = "a\x0cb c\rd\r\n" + "x" * 30 + " ZZWORD\ne\n"
TOML = (
    '[rules.R1b]\nlevel = "error"\n[[rules.R1b.limits]]\nglob = "AGENTS.md"\nmax_lines = 1\n'
    '[rules.R1d]\nlevel = "error"\nmax_chars = 20\n'
)
SNAPSHOTS = helpers.FIXTURES / "config-json-0.7.0"


class LineDefinitionTest(unittest.TestCase):
    def test_split_lines(self):
        self.assertEqual(_text.split_lines("a\x0cb c\rd\r\ne\n"), ["a\x0cb c", "d", "e"])
        self.assertEqual(_text.split_lines("a\n\nb"), ["a", "", "b"])
        self.assertEqual(_text.split_lines(""), [])

    def test_count_and_line_numbers_by_lf_crlf_cr(self):
        r = helpers.run_new(helpers.make_repo({"AGENTS.md": TEXT.encode("utf-8"), CFG: TOML}))
        self.assertIn("AGENTS.md: error: R1b: file is 4 lines, limit 1", r.stdout)
        self.assertIn("AGENTS.md:3: error: R1d: line is 37 characters, limit 20", r.stdout)

    def test_removed_rule_in_disable_directive_is_an_error_naming_the_removal(self):
        root = helpers.make_repo({"AGENTS.md": "<!-- agentfile-lint-disable-next-line R4b -- old -->\ncurrently active\n"})
        r = helpers.run_new(root)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("R4b (narrative-words) was removed in 0.12.0", r.stdout)


class BlockJoinTest(unittest.TestCase):
    def test_lone_cr_before_a_block_and_lf_after_it_stay_two_lines(self):
        toml = (
            '[shared.size]\nexcluded_blocks = [{ begin = "<B>", end = "<E>" }]\n'
            '[rules.R1b]\nlevel = "error"\n[[rules.R1b.limits]]\nglob = "AGENTS.md"\nmax_lines = 1\n'
        )
        # Outside the block: "a", an empty line, "b" (the block eats one trailing LF).
        r = helpers.run_new(helpers.make_repo({"AGENTS.md": b"a\r<B>x<E>\n\nb", CFG: toml}))
        self.assertIn("AGENTS.md: error: R1b: file is 3 lines, limit 1", r.stdout)


class ConfigJsonTest(unittest.TestCase):
    def test_matches_the_0_7_0_snapshot(self):
        root = helpers.make_repo({})
        for preset in ("default", "strict"):
            with self.subTest(preset=preset):
                (root / "p.toml").write_text(f'extends = "preset:{preset}"\n')
                r = helpers.run_new(root, "config", "--format", "json", "--config", "p.toml")
                self.assertEqual(r.returncode, 0, r.stderr)
                # 0.8.0 and 0.9.0 add keys and 0.12.0 removes R4b: with those adjusted (and the globs below restored), the parsed output equals the 0.7.0 snapshot.
                doc = json.loads(r.stdout)
                expected = json.loads((SNAPSHOTS / f"{preset}.json").read_text())
                expected["rules"].pop("R4b")
                expected["rules"].pop("R5b")
                expected["rules"].pop("R6")
                expected["allowlist"].pop("warn_days")
                self.assertEqual(doc["discover"].pop("extend_globs"), [])
                self.assertEqual(doc["shared"]["duplicates"].pop("exclude"), [])
                self.assertEqual(doc["discover"].pop("skill_globs"), ["**/SKILL.md"])        # 0.9.0
                self.assertEqual(doc["discover"].pop("extend_skill_globs"), [])
                self.assertNotIn("skills", doc)
                self.assertEqual(doc["rules"].pop("S3"), {"level": "error", "max_chars": 1536})
                self.assertEqual([doc["rules"].pop(f"S{i}")["level"] for i in (1, 4, 12)], ["error"] * 3)
                self.assertEqual(doc["rules"].pop("S2"), {"level": "error" if preset == "strict" else "off"})
                self.assertEqual([doc["rules"].pop(f"S{i}") for i in range(5, 12)], [{"level": "off"}] * 7)
                self.assertEqual(doc["discover"].pop("hooks_globs"), ["**/.claude/settings.json", "**/.claude/settings.local.json"])
                self.assertEqual(doc["discover"].pop("extend_hooks_globs"), [])
                self.assertEqual(doc["discover"].pop("mcp_globs"), [".mcp.json"])
                self.assertEqual(doc["discover"].pop("extend_mcp_globs"), [])
                self.assertEqual([doc["rules"].pop(f"H{i}") for i in range(1, 9)], [{"level": "error"}] * 8)
                h9 = doc["rules"].pop("H9")                                                 # 0.11.0
                self.assertEqual((h9["level"], sorted(h9["keys"])), ("error", ["defaultMode", "deny", "disallowedTools", "mcpServers"]))
                self.assertEqual(h9["ignore"], [])
                self.assertEqual(doc["rules"].pop("A7"), {"level": "error"})
                # 0.10.0: subagent files (A1 to A5) and the project directory spellings of H7 and H8.
                self.assertEqual(doc["discover"].pop("agents_globs"), ["**/.claude/agents/**/*.md"])
                self.assertEqual(doc["discover"].pop("extend_agents_globs"), [])
                self.assertEqual(doc["shared"].pop("hooks"), {"project_dir": ["$CLAUDE_PROJECT_DIR", "${CLAUDE_PROJECT_DIR}"]})
                self.assertEqual(doc["rules"].pop("A2"), {"level": "error", "ignore": ["**/README.md"]})
                self.assertEqual([doc["rules"].pop(f"A{i}") for i in (1, 3, 4, 5)], [{"level": "error"}] * 4)
                self.assertEqual(doc["rules"].pop("A6"), {"level": "error"})                 # 0.11.0
                a = doc["shared"].pop("agents")
                self.assertEqual((len(a["tools"]), "Bash" in a["tools"], a["extend_tools"]), (57, True, []))
                self.assertEqual([doc["rules"].pop(f"M{i}") for i in range(1, 5)], [{"level": "error"}] * 4)
                self.assertEqual(doc["discover"].pop("docs_globs"), [])
                self.assertEqual(doc["discover"].pop("extend_docs_globs"), [])
                self.assertEqual(doc["discover"].pop("codex_globs"), ["**/.codex/config.toml"])
                self.assertEqual(doc["discover"].pop("extend_codex_globs"), [])
                self.assertEqual(doc["discover"].pop("agy_hooks_globs"), ["**/.agents/hooks.json", "**/.agent/hooks.json"])
                self.assertEqual(doc["discover"].pop("extend_agy_hooks_globs"), [])
                self.assertEqual(doc["discover"].pop("agy_mcp_globs"), ["**/.agents/mcp_config.json", "**/.agents/plugins/*/mcp_config.json"])
                self.assertEqual(doc["discover"].pop("extend_agy_mcp_globs"), [])
                self.assertEqual(doc["rules"].pop("D1"), {"level": "error", "max_bytes": 45000, "limits": []})
                self.assertEqual(doc["rules"].pop("D2"), {"level": "error", "max_lines": 800, "limits": []})
                self.assertEqual(doc["rules"].pop("D3"), {"level": "error", "max_chars": 1500, "limits": []})
                self.assertEqual(doc["rules"].pop("D4"), {"level": "error"})
                self.assertEqual([doc["rules"].pop(f"X{i}") for i in range(1, 5)], [{"level": "error"}] * 4)
                self.assertEqual([doc["rules"].pop(f"G{i}") for i in range(1, 6)], [{"level": "error"}] * 5)
                self.assertEqual(doc["rules"].pop("R1e")["level"], "error")
                # 0.10.0: rule files (P1 to P5) and the compaction estimate (S13, strict only).
                self.assertEqual([doc["rules"].pop(f"P{i}")["level"] for i in (1, 2, 3, 5)], ["error"] * 4)
                self.assertEqual(doc["rules"].pop("P4"), {"level": "error", "keys": ["path", "glob", "globs"]})
                self.assertEqual(doc["rules"].pop("S14"), {"level": "error"})
                self.assertEqual(doc["rules"].pop("S13"), {"level": "error" if preset == "strict" else "off", "max_tokens": 5000})
                for table in expected["rules"].values():
                    if table["level"] == "warn":
                        table["level"] = "error"
                expected["rules"]["R1a"]["limits"] = (
                    [{"glob": "**/GEMINI.md", "max_bytes": 24000}, {"glob": "**/.agents/rules/*.md", "max_bytes": 24000}]
                    if preset == "strict"
                    else [{"glob": "**/.agents/rules/*.md", "max_bytes": 24000}]
                )
                expected["rules"]["R1b"]["level"] = "error" if preset == "strict" else "off"
                expected["rules"]["R1c"]["limits"] = [
                    {"globs": ["**/AGENTS.override.md", "**/AGENTS.md"], "max_bytes": 32768, "codex_config": True},
                ]
                expected["rules"]["R3a"]["level"] = "error" if preset == "strict" else "off"
                expected["rules"]["R3a"]["test_defs"][0]["name"] = "Test[A-Z][A-Za-z0-9_]*"
                globs = doc["discover"]["globs"]
                self.assertEqual(globs, [
                    "AGENTS.md", "**/AGENTS.md", "AGENTS.override.md", "**/AGENTS.override.md",
                    "CLAUDE.md", "**/CLAUDE.md", "**/CLAUDE.local.md", "**/.claude/rules/**/*.md",
                    "GEMINI.md", "**/GEMINI.md", "**/.agents/rules/*.md",
                ])
                doc["discover"]["globs"] = expected["discover"]["globs"]
                self.assertEqual(doc, expected)

    def test_prints_the_effective_table_of_a_multi_id_module(self):
        # A defaulted key a module fills in shows up, though no config file writes it.
        real = rot.validate

        def with_default(shared, tables):
            params, effective = real(shared, tables)
            return params, {**effective, "R4a": {**effective["R4a"], "fake_default": 3}}

        with mock.patch.object(rot, "validate", with_default):
            cfg = config_mod.load(None, config_mod.datetime.date(2026, 1, 1))
        self.assertEqual(cfg.rules["R4a"]["fake_default"], 3)
        self.assertEqual(config_mod.to_jsonable(cfg)["rules"]["R4a"]["fake_default"], 3)


if __name__ == "__main__":
    unittest.main()

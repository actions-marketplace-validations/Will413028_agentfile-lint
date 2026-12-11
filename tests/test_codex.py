"""Codex rules (X1 to X4; docs/rules.md "X1 to X4 Codex config") and AGENTS.override.md budget."""
import json
import unittest

from helpers import make_repo, run_new


def lint(files: dict[str, str | bytes], config: str | None = None):
    files = dict(files)
    files.setdefault("AGENTS.md", "ok\n")
    if config is not None:
        files[".agentfile-lint.toml"] = config
    root = make_repo(files)
    r = run_new(root, "--format", "json", "--today", "2026-12-06")
    if r.returncode == 2:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout), r


class CodexConfigTest(unittest.TestCase):
    def test_valid_config_and_empty_report_nothing(self):
        cfg = (
            'model = "gpt-5"\n'
            "project_doc_max_bytes = 65536\n"
            'project_doc_fallback_filenames = ["TEAM_GUIDE.md"]\n\n'
            "[mcp_servers.docs]\n"
            'url = "https://developers.example.com/mcp"\n\n'
            "[mcp_servers.local]\n"
            'command = "node"\nargs = ["server.js"]\n'
            '[mcp_servers.local.env]\nFOO = "bar"\n\n'
            "[skills.bundled]\nenabled = false\n\n"
            '[[skills.config]]\npath = ".agents/skills/a/SKILL.md"\nenabled = true\n\n'
            "[[skills.config]]\nenabled = false\n"
        )
        self.assertEqual(lint({".codex/config.toml": cfg})[0]["findings"], [])
        self.assertEqual(lint({".codex/config.toml": "  \n"})[0]["findings"], [])

    def test_invalid_toml_is_x1(self):
        doc, r = lint({".codex/config.toml": "model = [unterminated\n"})
        self.assertEqual(r.returncode, 1)
        self.assertEqual([(f["file"], f["rule"], f["level"]) for f in doc["findings"]], [(".codex/config.toml", "X1", "error")])

    def test_project_doc_fields_checked_by_x2(self):
        for bad in (
            "project_doc_max_bytes = true\n",
            "project_doc_max_bytes = 0\n",
            'project_doc_fallback_filenames = "TEAM.md"\n',
            'project_doc_fallback_filenames = [""]\n',
        ):
            doc, r = lint({".codex/config.toml": bad})
            self.assertEqual(r.returncode, 1, bad)
            self.assertEqual([f["rule"] for f in doc["findings"]], ["X2"], bad)

    def test_mcp_servers_checked_by_x3(self):
        for bad in (
            'mcp_servers = "bad"\n',
            "[mcp_servers.bad]\nargs = []\n",
            '[mcp_servers.bad]\ncommand = "x"\nargs = "not-a-list"\n',
            '[mcp_servers.bad]\nurl = "https://x"\nenv = "not-a-table"\n',
        ):
            doc, r = lint({".codex/config.toml": bad})
            self.assertEqual(r.returncode, 1, bad)
            self.assertEqual([f["rule"] for f in doc["findings"]], ["X3"], bad)

    def test_skills_checked_by_x4(self):
        for bad in (
            'skills = "bad"\n',
            '[skills.bundled]\nenabled = "yes"\n',
            '[[skills.config]]\npath = "ok/SKILL.md"\n',
            '[[skills.config]]\npath = 123\nenabled = false\n',
            '[[skills.config]]\npath = "ok/SKILL.md"\nenabled = "no"\n',
        ):
            doc, r = lint({".codex/config.toml": bad})
            self.assertEqual(r.returncode, 1, bad)
            self.assertEqual([f["rule"] for f in doc["findings"]], ["X4"], bad)

    def test_agents_override_has_32k_r1c_limit(self):
        doc, r = lint({"AGENTS.override.md": "a" * 20_000 + "\n", "sub/AGENTS.override.md": "b" * 13_000 + "\n"})
        self.assertEqual(r.returncode, 1)
        self.assertEqual([(f["file"], f["rule"]) for f in doc["findings"]], [("sub/AGENTS.override.md", "R1c")])

    def test_agents_and_override_share_32k_r1c_budget_with_shadowing(self):
        doc, r = lint({"AGENTS.md": "a" * 20_000 + "\n", "sub/AGENTS.override.md": "b" * 15_000 + "\n"})
        self.assertEqual(r.returncode, 1)
        self.assertEqual([(f["file"], f["rule"]) for f in doc["findings"]], [("sub/AGENTS.override.md", "R1c")])
        self.assertIn("(AGENTS.md)", doc["findings"][0]["message"])

        doc, r = lint({"AGENTS.override.md": "a" * 20_000 + "\n", "sub/AGENTS.md": "b" * 15_000 + "\n"})
        self.assertEqual(r.returncode, 1)
        self.assertEqual([(f["file"], f["rule"]) for f in doc["findings"]], [("sub/AGENTS.md", "R1c")])
        self.assertIn("(AGENTS.override.md)", doc["findings"][0]["message"])

        # Same-directory AGENTS.override.md shadows AGENTS.md so the combined path counts only the override.
        doc, r = lint({
            "AGENTS.md": "a" * 25_000 + "\n",
            "AGENTS.override.md": "b" * 10_000 + "\n",
            "sub/AGENTS.md": "c" * 15_000 + "\n",
        })
        self.assertEqual(r.returncode, 0)
        self.assertEqual(doc["findings"], [])

    def test_r1c_honors_project_doc_max_bytes_from_codex_config(self):
        big = "a" * 50_000 + "\n"
        # Without .codex/config.toml, 50 KB exceeds the default 32 KiB Codex budget.
        doc, r = lint({"AGENTS.md": big})
        self.assertEqual((r.returncode, [f["rule"] for f in doc["findings"]]), (1, ["R1c"]))
        # With a raised project_doc_max_bytes, 50 KB passes.
        doc, r = lint({"AGENTS.md": big, ".codex/config.toml": "project_doc_max_bytes = 98304\n"})
        self.assertEqual((r.returncode, doc["findings"]), (0, []))
        # Exceeding the raised limit still triggers R1c using the Codex limit in the message.
        doc, r = lint({"AGENTS.md": "a" * 50_000 + "\n", "sub/AGENTS.md": "b" * 50_000 + "\n", ".codex/config.toml": "project_doc_max_bytes = 98304\n"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("limit 98304", doc["findings"][0]["message"])
        # Invalid or non-positive project_doc_max_bytes falls back to 32768 without crashing.
        doc, r = lint({"AGENTS.md": big, ".codex/config.toml": "project_doc_max_bytes = 0\n"})
        self.assertEqual(sorted(f["rule"] for f in doc["findings"]), ["R1c", "X2"])
        # Explicit custom R1c limits without codex_config ignore .codex/config.toml.
        custom = '[[rules.R1c.limits]]\nglob = "**/AGENTS.md"\nmax_bytes = 32768\n'
        doc, r = lint({"AGENTS.md": big, ".codex/config.toml": "project_doc_max_bytes = 98304\n"}, config=custom)
        self.assertEqual((r.returncode, [f["rule"] for f in doc["findings"]]), (1, ["R1c"]))


if __name__ == "__main__":
    unittest.main()

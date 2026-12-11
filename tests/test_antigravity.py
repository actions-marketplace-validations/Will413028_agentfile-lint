"""Antigravity rules (G1 to G5) and GEMINI.md / .agents/rules/*.md 24 KB limit."""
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


class AntigravityTest(unittest.TestCase):
    def test_valid_hooks_and_mcp_report_nothing(self):
        hooks = json.dumps({
            "lint-checker": {
                "PostToolUse": [{"matcher": "run_command", "hooks": [{"type": "command", "command": "./lint.sh", "timeout": 10}]}],
            },
            "reminder": {
                "enabled": False,
                "PreInvocation": [
                    {"type": "command", "command": "./remind.sh"},
                    {"type": "prompt", "prompt": "Check constraints before replying"},
                ],
            },
        })
        mcp = json.dumps({
            "mcpServers": {
                "local": {"command": "python3", "args": ["-m", "srv"], "env": {"A": "1"}},
                "remote": {"url": "https://mcp.example.com/mcp"},
                "legacy": {"serverUrl": "https://legacy.example.com/mcp"},
            },
        })
        self.assertEqual(lint({".agents/hooks.json": hooks, ".agents/mcp_config.json": mcp})[0]["findings"], [])

    def test_hooks_validation_g1_g2_g3(self):
        doc, r = lint({".agents/hooks.json": "{"})
        self.assertEqual((r.returncode, [f["rule"] for f in doc["findings"]]), (1, ["G1"]))

        bad_event = json.dumps({"h": {"enabled": "yes", "PreToolUseFake": []}})
        doc, r = lint({".agents/hooks.json": bad_event})
        self.assertEqual((r.returncode, sorted({f["rule"] for f in doc["findings"]})), (1, ["G2"]))

        bad_handler = json.dumps({
            "a": {"PreToolUse": [{"matcher": 1, "hooks": [{"command": ""}]}]},
            "b": {"Stop": [{"command": "ok", "timeout": 0}]},
            "c": {"PreInvocation": [{"type": "prompt"}, {"type": "http", "url": "https://x.test"}]},
        })
        doc, r = lint({".agent/hooks.json": bad_handler})
        self.assertEqual((r.returncode, {f["rule"] for f in doc["findings"]}), (1, {"G3"}))
        self.assertEqual(len(doc["findings"]), 5)

    def test_mcp_validation_g4_g5(self):
        doc, r = lint({".agents/mcp_config.json": json.dumps({"other": {}})})
        self.assertEqual((r.returncode, [f["rule"] for f in doc["findings"]]), (1, ["G4"]))

        bad = json.dumps({"mcpServers": {"a": {"args": "x"}, "b": {"command": "x", "env": []}}})
        doc, r = lint({".agents/plugins/p/mcp_config.json": bad})
        self.assertEqual((r.returncode, {f["rule"] for f in doc["findings"]}), (1, {"G5"}))

    def test_gemini_and_agents_rules_enforce_24k_r1a_cap(self):
        files = {
            "GEMINI.md": "a" * 24_001,
            ".agents/rules/strict.md": "b" * 24_001,
            "sub/GEMINI.md": "c" * 24_000,
        }
        # Default caps `.agents/rules/*.md` only; `preset:strict` also caps `GEMINI.md`.
        doc, r = lint(files)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(
            sorted((f["file"], f["rule"]) for f in doc["findings"]),
            [(".agents/rules/strict.md", "R1a")],
        )
        doc, r = lint(files, 'extends = ["preset:strict"]\n')
        self.assertEqual(r.returncode, 1)
        self.assertEqual(
            sorted((f["file"], f["rule"]) for f in doc["findings"]),
            [(".agents/rules/strict.md", "R1a"), ("GEMINI.md", "R1a")],
        )


if __name__ == "__main__":
    unittest.main()

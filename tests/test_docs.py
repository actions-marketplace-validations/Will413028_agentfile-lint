"""Reference documents (D1 to D3; docs/rules.md "D1 to D3 reference docs")."""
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
        return None, r
    return json.loads(r.stdout), r


class DocsFamilyTest(unittest.TestCase):
    def test_default_docs_globs_empty_reports_nothing(self):
        big = ("x" * 2_000 + "\n") * 30
        doc, r = lint({"docs/modules/big.md": big})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(doc["findings"], [])

    def test_discovers_docs_globs_and_extend_docs_globs_including_subdirs(self):
        cfg = (
            '[discover]\n'
            'docs_globs = ["docs/modules/*.md"]\n'
            'extend_docs_globs = ["docs/modules/sub/*.md"]\n'
        )
        doc, _ = lint({
            "docs/modules/a.md": "a" * 1_600 + "\n",
            "docs/modules/sub/b.md": "b" * 1_600 + "\n",
            "docs/other/c.md": "c" * 2_000 + "\n",
        }, cfg)
        found = {(f["file"], f["line"], f["rule"]) for f in doc["findings"]}
        self.assertEqual(found, {
            ("docs/modules/a.md", 1, "D3"),
            ("docs/modules/sub/b.md", 1, "D3"),
        })

    def test_d1_doc_bytes_boundary_and_custom_limit(self):
        cfg = '[discover]\ndocs_globs = ["docs/*.md"]\n[rules.D1]\nlevel = "error"\nmax_bytes = 20\n'
        doc, r = lint({
            "docs/exact.md": "a" * 19 + "\n",
            "docs/over.md": "a" * 20 + "\n",
        }, cfg)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(
            [(f["file"], f["line"], f["rule"], f["level"]) for f in doc["findings"]],
            [("docs/over.md", None, "D1", "error")],
        )

    def test_d2_doc_lines_boundary_and_custom_limit(self):
        cfg = '[discover]\ndocs_globs = ["docs/*.md"]\n[rules.D2]\nlevel = "error"\nmax_lines = 3\n'
        doc, r = lint({
            "docs/three.md": "a\nb\nc\n",
            "docs/four.md": "a\nb\nc\nd\n",
        }, cfg)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(
            [(f["file"], f["line"], f["rule"], f["level"]) for f in doc["findings"]],
            [("docs/four.md", None, "D2", "error")],
        )

    def test_d3_doc_line_chars_boundary_and_custom_limit(self):
        cfg = '[discover]\ndocs_globs = ["docs/*.md"]\n[rules.D3]\nlevel = "error"\nmax_chars = 10\n'
        doc, r = lint({
            "docs/ok.md": "1234567890\n",
            "docs/long.md": "ok\n" + "0123456789x" + "\nok\n",
        }, cfg)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(
            [(f["file"], f["line"], f["rule"], f["level"]) for f in doc["findings"]],
            [("docs/long.md", 2, "D3", "error")],
        )

    def test_family_isolation_r_rules_skip_docs_and_d_rules_skip_agents(self):
        cfg = (
            '[discover]\n'
            'docs_globs = ["docs/*.md"]\n'
            '[rules.R1a]\nlimits = [{ glob = "**/*", max_bytes = 5 }]\n'
            '[rules.R4a]\nlevel = "error"\n'
            '[rules.D1]\nlevel = "error"\nmax_bytes = 10\n'
        )
        doc, r = lint({
            "AGENTS.md": "0123456789abcdef\n",
            "docs/2026-01-01-spec.md": "12345678\n",
        }, cfg)
        self.assertEqual(r.returncode, 1)
        self.assertEqual([(f["file"], f["rule"]) for f in doc["findings"]], [("AGENTS.md", "R1a")])

    def test_overrides_apply_to_d_rules(self):
        cfg = (
            '[discover]\n'
            'docs_globs = ["docs/*.md"]\n'
            '[rules.D3]\nlevel = "error"\nmax_chars = 10\n'
            '[[overrides]]\npaths = ["docs/legacy.md"]\nrules = { D3 = "off" }\nreason = "legacy table"\n'
        )
        doc, r = lint({
            "docs/legacy.md": "x" * 20 + "\n",
            "docs/current.md": "x" * 20 + "\n",
        }, cfg)
        self.assertEqual(r.returncode, 1)
        self.assertEqual([f["file"] for f in doc["findings"]], ["docs/current.md"])

    def test_invalid_docs_rule_config_exits_2(self):
        for bad in (
            "[rules.D1]\nunknown_key = 1\n",
            "[rules.D2]\nmax_lines = 0\n",
            "[rules.D3]\nmax_chars = true\n",
        ):
            _, r = lint({}, bad)
            self.assertEqual(r.returncode, 2, bad)

    def test_d1_to_d3_per_glob_limits_first_match_wins(self):
        cfg = (
            '[discover]\n'
            'docs_globs = ["docs/**/*.md"]\n'
            '[rules.D1]\nmax_bytes = 500\nlimits = [{ glob = "docs/big/*.md", max_bytes = 10 }]\n'
            '[rules.D2]\nmax_lines = 50\nlimits = [{ glob = "docs/short/*.md", max_lines = 2 }]\n'
            '[rules.D3]\nmax_chars = 100\nlimits = [{ glob = "docs/wide/*.md", max_chars = 200 }, { glob = "docs/**/*.md", max_chars = 20 }]\n'
        )
        doc, r = lint({
            "docs/big/a.md": "12345678901",
            "docs/short/b.md": "a\nb\nc\n",
            "docs/wide/c.md": "x" * 50 + "\n",
            "docs/normal/d.md": "x" * 25 + "\n",
        }, cfg)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(
            sorted((f["file"], f["rule"]) for f in doc["findings"]),
            [("docs/big/a.md", "D1"), ("docs/normal/d.md", "D3"), ("docs/short/b.md", "D2")],
        )

    def test_d4_doc_links_finds_missing_relative_targets(self):
        cfg = '[discover]\ndocs_globs = ["docs/**/*.md"]\n'
        files = {
            "docs/index.md": "See [ok](sub/part.md), [external](https://example.com), [broken](sub/missing.md)\n",
            "docs/sub/part.md": "Back [index](../index.md) and `[ignored](nope.md)`\n",
        }
        doc, r = lint(files, cfg)
        self.assertEqual(r.returncode, 1)
        self.assertEqual([(f["file"], f["line"], f["rule"]) for f in doc["findings"]], [("docs/index.md", 1, "D4")])


if __name__ == "__main__":
    unittest.main()

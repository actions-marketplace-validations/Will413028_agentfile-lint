"""Quality gates: suppression comment ratchet and discovered test-count floor."""
from __future__ import annotations

import io
import re
import subprocess
import tokenize
import unittest

import helpers

MAX_SUPPRESSIONS = 0
MIN_TEST_COUNT = 639

_SUPPRESSION_RE = re.compile(
    r"#\s*(?:"
    + "|".join([
        "no" + "qa",
        "ruff" + r":\s*ignore",
        "type" + r":\s*ignore",
        "pyright" + r":\s*ignore",
    ])
    + r")\b",
    re.IGNORECASE,
)


def count_suppressions_in_source(source: str) -> int:
    count = 0
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type == tokenize.COMMENT and _SUPPRESSION_RE.search(tok.string):
            count += 1
    return count


def _tracked_python_files() -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(helpers.REPO), "ls-files", "-z", "agentfile_lint", "tests"],
        check=True,
        capture_output=True,
    ).stdout.decode("utf-8")
    return [
        p
        for p in out.split("\0")
        if p.endswith(".py")
        and not p.startswith("agentfile_lint/_yaml/")
        and not p.startswith("tests/fixtures/legacy-oracle/")
    ]


class QualityGatesTest(unittest.TestCase):
    def test_suppression_count_does_not_increase(self):
        found: list[tuple[str, int]] = []
        total = 0
        for rel in _tracked_python_files():
            n = count_suppressions_in_source((helpers.REPO / rel).read_text(encoding="utf-8"))
            if n:
                found.append((rel, n))
                total += n
        self.assertLessEqual(total, MAX_SUPPRESSIONS, f"suppression comments exceeded {MAX_SUPPRESSIONS}: {found}")

    def test_suppression_counter_catches_every_directive_spelling(self):
        samples = [
            "x = 1  # " + "no" + "qa\n",
            "import os  # " + "no" + "qa: F401\n",
            "x = 1  # " + "ruff" + ": ignore[S101]\n",
            "x: int = 'a'  # " + "type" + ": ignore[assignment]\n",
            "x: int = 'a'  # " + "pyright" + ": ignore[reportAssignmentType]\n",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(count_suppressions_in_source(sample), 1)
        prose = 'msg = "# ' + "no" + 'qa: F401"\n'
        self.assertEqual(count_suppressions_in_source(prose), 0)

    def test_discovered_test_count_does_not_decrease(self):
        suite = unittest.defaultTestLoader.discover(str(helpers.REPO / "tests"))
        count = suite.countTestCases()
        self.assertGreaterEqual(count, MIN_TEST_COUNT, f"test count dropped below {MIN_TEST_COUNT}: {count}")


if __name__ == "__main__":
    unittest.main()

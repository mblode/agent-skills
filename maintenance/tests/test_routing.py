import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class RoutingCoverage(unittest.TestCase):
    def test_public_cases_match_catalogue(self):
        cases = (ROOT / "maintenance/routing-cases.tsv").read_text(encoding="utf-8")
        labels = set()
        for line in cases.splitlines():
            label, prompt = line.split("\t")
            self.assertTrue(prompt.strip(), f"Empty prompt for {label}")
            labels.add(label)
        skills = {path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md")}
        self.assertSetEqual(labels, skills | {"none"})

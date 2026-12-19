"""Exercise the shared CLI contract against disposable repositories."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

VALIDATOR = Path(__file__).resolve().parents[2] / 'skills/agent-skills-creator/scripts/validate.sh'


class ValidatorContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        self.skill = self.repo / 'skills/example'
        self.skill.mkdir(parents=True)
        self.md = self.skill / 'SKILL.md'
        self.md.write_text('---\nname: example\ndescription: Reviews examples. Use when reviewing examples.\n---\n\n# Example\n\nReviews examples.\n')
        (self.repo / 'README.md').write_text('1 skills\n\n[example](skills/example/SKILL.md)\n')

    def run_validator(self, policy='public'):
        result = subprocess.run([str(VALIDATOR), '--format', 'tsv', '--policy', policy,
                                 '--repo', str(self.repo)], capture_output=True, text=True)
        rows = [line.split('\t') for line in result.stdout.splitlines()]
        self.assertTrue(rows, result.stderr)
        self.assertTrue(all(len(row) == 5 for row in rows), result.stdout)
        return result.returncode, rows

    def test_public_and_private_contract(self):
        self.assertEqual(self.run_validator()[0], 0)
        (self.repo / 'README.md').write_text('| Skill | Description |\n| `example` | Example |\n')
        self.md.write_text(self.md.read_text() + '\nUse /Users/example/private-vault.\n')
        self.assertEqual(self.run_validator('private')[0], 0)
        code, rows = self.run_validator()
        self.assertEqual(code, 1)
        self.assertTrue(any(r[1] == 'FAIL' and r[3] == 'no-absolute-paths' for r in rows))

    def test_portable_metadata_rejected_by_both_policies(self):
        self.md.write_text(self.md.read_text().replace('name: example', 'metadata: {version: 1}\nname: example'))
        for policy in ['public', 'private']:
            code, rows = self.run_validator(policy)
            self.assertEqual(code, 1)
            self.assertTrue(any(r[1] == 'FAIL' and r[3] == 'metadata-types' for r in rows))

    def test_empty_leftovers_and_nonempty_broken_skills(self):
        leftover = self.repo / 'skills/retired'
        leftover.mkdir()
        self.assertEqual(self.run_validator()[0], 0)
        (leftover / 'notes.txt').write_text('Not a skill')
        code, rows = self.run_validator()
        self.assertEqual(code, 1)
        self.assertTrue(any(r[:4] == ['retired', 'FAIL', 'format', 'skill-md-present'] for r in rows))

    def test_stale_catalogue_entry_is_rejected(self):
        with (self.repo / 'README.md').open('a') as file:
            file.write('[gone](skills/gone/SKILL.md)\n')
        self.assertEqual(self.run_validator()[0], 1)

    def test_long_reference_uses_canonical_100_line_threshold(self):
        reference = self.skill / 'references/details.md'
        reference.parent.mkdir()
        with self.md.open('a') as file:
            file.write('\nRead [details](references/details.md).\n')
        reference.write_text('# Details\n' + 'Detail.\n' * 100)
        code, rows = self.run_validator()
        self.assertEqual(code, 1)
        self.assertTrue(any(r[1] == 'FAIL' and r[3] == 'toc-over-100-lines' for r in rows))
        reference.write_text('# Details\n\n## Contents\n' + 'Detail.\n' * 100)
        self.assertEqual(self.run_validator()[0], 0)

    def test_body_over_compaction_budget_fails(self):
        self.md.write_text(self.md.read_text() + 'A long detail sentence that pads the body well past the budget.\n' * 300)
        code, rows = self.run_validator()
        self.assertEqual(code, 1)
        self.assertTrue(any(r[1] == 'FAIL' and r[3] == 'body-within-compaction-budget' for r in rows))

    def test_empty_cases_cannot_claim_coverage(self):
        cases = self.skill / 'evals/evals.json'
        cases.parent.mkdir()
        cases.write_text(json.dumps({'skill_name': 'example', 'evals': []}))
        for policy in ['public', 'private']:
            code, rows = self.run_validator(policy)
            self.assertEqual(code, 1)
            self.assertTrue(any(r[1] == 'FAIL' and r[3] == 'eval-scenarios' for r in rows))

    def test_unreferenced_markdown_is_unreachable(self):
        reference = self.skill / 'references/lost.md'
        reference.parent.mkdir()
        reference.write_text('# Lost\n')
        code, rows = self.run_validator()
        self.assertEqual(code, 1)
        self.assertTrue(any(r[1] == 'FAIL' and r[3] == 'all-md-reachable' for r in rows))
        with self.md.open('a') as file:
            file.write('\nSee lost.md in the index.\n')
        self.assertEqual(self.run_validator()[0], 0)

    def test_legal_notice_is_not_a_workflow_track(self):
        (self.skill / 'NOTICE.md').write_text('MIT License\n\nCopyright Example\n')
        self.md.write_text(self.md.read_text() + '\nLicense attribution: [notice](NOTICE.md).\n')
        code, rows = self.run_validator()
        self.assertEqual(code, 0, rows)

        # A notice does not grant an exemption to ordinary root content.
        (self.skill / 'GUIDE.md').write_text('# Guide\n')
        self.md.write_text(self.md.read_text() + '\nRead [guide](GUIDE.md).\n')
        code, rows = self.run_validator()
        self.assertEqual(code, 1)
        for check in ['kebab-case-filenames', 'root-md-hub-only']:
            self.assertTrue(any(r[1] == 'FAIL' and r[3] == check for r in rows), rows)

    def test_relative_home_folder_is_not_an_absolute_path(self):
        (self.skill / 'evals').mkdir(exist_ok=True)
        (self.skill / 'evals/notes.json').write_text('{"home": "evals/home/writer"}\n')
        code, rows = self.run_validator()
        self.assertEqual(code, 0, rows)
        (self.skill / 'evals/notes.json').write_text('{"path": "/home/writer/notes"}\n')
        code, rows = self.run_validator()
        self.assertTrue(any(r[1] == 'FAIL' and r[3] == 'no-absolute-paths' for r in rows), rows)

    def test_fixture_repositories_keep_real_file_names(self):
        fixture = self.skill / 'evals/fixtures/sample/base'
        fixture.mkdir(parents=True)
        (fixture / 'AGENTS.md').write_text('# Agents\n\nSee [setup](docs/setup.md).\n')
        code, rows = self.run_validator()
        self.assertEqual(code, 0, rows)

    def test_notice_cannot_make_workflow_guidance_reachable(self):
        reference = self.skill / 'references/hidden.md'
        reference.parent.mkdir()
        reference.write_text('# Hidden workflow\n')
        (self.skill / 'NOTICE.md').write_text('MIT attribution mentions hidden.md.\n')
        self.md.write_text(self.md.read_text() + '\nLicense attribution: [notice](NOTICE.md).\n')
        code, rows = self.run_validator()
        self.assertEqual(code, 1)
        self.assertTrue(any(r[1] == 'FAIL' and r[3] == 'all-md-reachable' for r in rows), rows)
        self.md.write_text(self.md.read_text() + '\nRead [workflow](references/hidden.md).\n')
        self.assertEqual(self.run_validator()[0], 0)

    def test_eval_fixture_markdown_is_exempt_from_reachability(self):
        fixture = self.skill / 'evals/files/profile/slack.md'
        fixture.parent.mkdir(parents=True)
        fixture.write_text('# Slack\n')
        code, rows = self.run_validator()
        self.assertEqual(code, 0, [r for r in rows if r[1] == 'FAIL'])

    def test_retired_name_and_dead_link_fail(self):
        maintenance = self.repo / 'maintenance'
        maintenance.mkdir()
        (maintenance / 'retired-names.tsv').write_text('# name\treplacement\nold-skill\texample\n')
        self.assertEqual(self.run_validator()[0], 0)
        self.md.write_text(self.md.read_text() + '\nFor the rest use `old-skill`.\n')
        code, rows = self.run_validator()
        self.assertEqual(code, 1)
        self.assertTrue(any(r[1] == 'FAIL' and r[3] == 'no-retired-names' for r in rows))
        self.md.write_text(self.md.read_text().replace('`old-skill`', '`example`') + '\nSee [notes](references/missing.md) and [a placeholder](url).\n')
        code, rows = self.run_validator()
        self.assertEqual(code, 1)
        self.assertTrue(any(r[1] == 'FAIL' and r[3] == 'md-links-resolve' and 'missing.md' in r[4] for r in rows))


if __name__ == '__main__':
    unittest.main()

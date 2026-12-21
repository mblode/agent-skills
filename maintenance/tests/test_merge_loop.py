"""Exercise the merge-loop controller offline: scratch repositories, stub gh and curl."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ASSETS = Path(__file__).resolve().parents[2] / 'skills/ci-speedup/assets/github'
LOOP = ASSETS / 'merge-loop/loop.sh'


class MergeLoop(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.repo = self.root / 'repo'
        self.bin = self.root / 'bin'
        self.tmp = self.root / 'tmp'
        for path in (self.repo, self.bin, self.tmp):
            path.mkdir()
        self.config = self.root / 'merge-loop.json'
        self.config.write_text((ASSETS / 'merge-loop.json').read_text())
        self.env = {'PATH': f'{self.bin}:{os.environ["PATH"]}', 'HOME': str(self.root),
                    'RUNNER_TEMP': str(self.tmp), 'MERGE_LOOP_CONFIG': str(self.config),
                    'GH_REPO': 'o/r', 'GIT_CONFIG_NOSYSTEM': '1',
                    'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@example.test',
                    'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@example.test'}
        # Any call a test did not stub fails instead of reaching the network.
        self.stub('gh', 'echo "unexpected gh $*" >&2; exit 97')
        self.stub('curl', 'echo "unexpected curl $*" >&2; exit 97')

    def stub(self, name, body):
        path = self.bin / name
        path.write_text('#!/usr/bin/env bash\n' + body + '\n')
        path.chmod(0o755)

    def loop(self, *args, **env):
        return subprocess.run(['bash', str(LOOP), *map(str, args)], cwd=self.repo, capture_output=True,
                              text=True, env={**self.env, **env})

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.repo, check=True, capture_output=True,
                              text=True, env=self.env).stdout.strip()

    def commit(self, files):
        """Write files (None deletes), commit, and return the sha."""
        if not (self.repo / '.git').exists():
            self.git('init', '-q', '-b', 'main')
        for name, text in files.items():
            path = self.repo / name
            if text is None:
                path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'change')
        return self.git('rev-parse', 'HEAD')


class Tier(MergeLoop):
    def tier(self, files):
        base = self.commit({'seed': 'x'})
        done = self.loop('tier', base, self.commit(files))
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def test_ordinary_paths_are_low(self):
        self.assertEqual(self.tier({'src/a b.ts': '1', 'docs/authoring.md': '1'}), 'low')

    def test_one_risky_path_is_high(self):
        self.assertEqual(self.tier({'src/a.ts': '1', 'packages/auth/session.ts': '1'}), 'high')

    def test_non_ascii_name_is_still_risky(self):
        self.assertEqual(self.tier({'.github/workflows/\u00e9.yml': '1'}), 'high')


class Guard(MergeLoop):
    TEST = "it('adds', () => {});\nit('subtracts', () => {});\n"

    def guard(self, files, kind=''):
        base = self.commit({'src/sum.ts': '1', 'src/sum.test.ts': self.TEST})
        done = self.loop('guard', base, self.commit(files), kind)
        self.assertIn(done.returncode, (0, 1), done.stderr)
        self.assertEqual(done.returncode == 1, bool(done.stdout), done.stdout)
        return done.stdout.splitlines()

    def test_clean_change_passes(self):
        self.assertEqual(self.guard({'src/sum.ts': '2', 'src/sum.test.ts': self.TEST + "it('more', () => {});\n"}), [])

    def test_forbidden_path(self):
        self.assertEqual(self.guard({'AGENTS.md': 'x'}), ['forbidden path: AGENTS.md'])

    def test_non_ascii_names_are_still_guarded(self):
        self.assertEqual(self.guard({'migrations/\u00e9.sql': 'x', 'src/\u00e9 \t.test.ts': "it.only('x', () => {});\n"}),
                         ['forbidden path: migrations/\u00e9.sql', 'skip or focus marker added: src/\u00e9 \t.test.ts'])

    def test_deleted_test_file(self):
        self.assertEqual(self.guard({'src/sum.test.ts': None}), ['deleted test file: src/sum.test.ts'])

    def test_removed_case(self):
        self.assertEqual(self.guard({'src/sum.test.ts': "it('adds', () => {});\n"}),
                         ['test cases removed: src/sum.test.ts (-1 +0)'])

    def test_added_skip(self):
        skipped = {'src/sum.test.ts': self.TEST.replace("it('adds'", "it.skip('adds'")}
        self.assertEqual(self.guard(skipped), ['skip or focus marker added: src/sum.test.ts'])

    def test_flake_task_may_skip(self):
        skipped = {'src/sum.test.ts': self.TEST.replace("it('adds'", "it.skip('adds'")}
        self.assertEqual(self.guard(skipped, 'flake'), [])

    def test_conflict_markers(self):
        self.assertEqual(self.guard({'src/sum.ts': '<<<<<<< HEAD\n1\n>>>>>>> other\n'}),
                         ['conflict markers left in the diff'])


class Decide(MergeLoop):
    def decide(self, *outcomes, action='bisect'):
        shas = [str(i) * 40 for i in range(1, len(outcomes) + 1)]
        decision = self.root / 'decision.json'
        decision.write_text(json.dumps({'action': action, 'check': 'test', 'reason': 'r', 'culprit': '',
                                        'head': shas[-1], 'shas': shas}))
        for sha, outcome in zip(shas, outcomes):
            if outcome:
                (self.root / f'result-{sha}').write_text(outcome + '\n')
        done = self.loop('decide', decision, self.root)
        self.assertEqual(done.returncode, 0, done.stderr)
        verdict = json.loads(done.stdout)
        return verdict['action'], verdict['culprit'][:1]

    def test_first_red_commit_is_the_culprit(self):
        self.assertEqual(self.decide('success', 'failure', 'failure'), ('revert', '2'))
        self.assertEqual(self.decide('failure', 'failure'), ('revert', '1'))

    def test_green_head_is_a_flake(self):
        self.assertEqual(self.decide('failure', 'success'), ('flake', ''))

    def test_unclear_results_escalate(self):
        self.assertEqual(self.decide('failure', 'success', 'failure'), ('escalate', ''))
        self.assertEqual(self.decide('success', 'cancelled'), ('escalate', ''))

    def test_missing_result_escalates(self):
        self.assertEqual(self.decide('success', None, 'failure'), ('escalate', ''))

    def test_other_decisions_pass_through(self):
        self.assertEqual(self.decide('success', action='infra'), ('infra', ''))


class RunCheck(MergeLoop):
    def setUp(self):
        super().setUp()
        self.config.write_text(json.dumps({'checks': {
            'unit': {'command': 'echo full; exit 3', 'pr_command': 'echo affected'},
            'lint': {'command': 'echo lint'}}}))

    def run_check(self, *args):
        done = self.loop('run-check', *args)
        return done.returncode, done.stdout.strip()

    def test_command_and_exit_code(self):
        self.assertEqual(self.run_check('unit'), (3, 'full'))
        self.assertEqual(self.run_check('unit', 'pr_command'), (0, 'affected'))

    def test_pr_command_falls_back(self):
        self.assertEqual(self.run_check('lint', 'pr_command'), (0, 'lint'))

    def test_unknown_check_is_an_error(self):
        self.assertEqual(self.run_check('nope'), (2, ''))


if __name__ == '__main__':
    unittest.main()

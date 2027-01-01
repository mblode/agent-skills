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

    def test_long_file_list_after_a_risky_path(self):
        # More paths than one pipe buffer holds, with the match first.
        files = {f'src/{"long-directory-name/" * 5}{i}.ts': '' for i in range(1500)}
        self.assertEqual(self.tier({'.github/a.yml': '1', **files}), 'high')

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


class Attribute(MergeLoop):
    HEAD = 'b' * 40

    def attribute(self, green, status='ahead', commits=1, check='typecheck'):
        replies = {
            'run view 9 ': {'headSha': self.HEAD, 'attempt': 1, 'createdAt': '2026-01-02T00:00:00Z',
                            'url': 'https://example.test/9', 'event': 'push',
                            'jobs': [{'name': f'check ({check})', 'conclusion': 'failure',
                                      'steps': [{'name': 'check', 'conclusion': 'failure'}]}]},
            'pr list ': [],
            'run list ': [{'databaseId': 8, 'headSha': green, 'conclusion': 'success',
                           'createdAt': '2026-01-01T00:00:00Z'}],
            'api repos/o/r/compare/': {'status': status, 'total_commits': commits,
                                       'commits': [{'sha': self.HEAD}] * commits}}
        cases = '\n'.join(f"  '{key}'*) printf '%s' '{json.dumps(value)}' ;;" for key, value in replies.items())
        self.stub('gh', f'case "$*" in\n{cases}\n  "issue list "*) ;;\n  *) echo "unexpected gh $*" >&2; exit 97 ;;\nesac')
        done = self.loop('attribute', 9)
        self.assertEqual(done.returncode, 0, done.stderr)
        verdict = json.loads(done.stdout)
        return verdict['action'], verdict['reason']

    def test_direct_parent_green_reverts(self):
        self.assertEqual(self.attribute('a' * 40)[0], 'revert')

    def test_template_never_reverts_on_tests(self):
        for check in ('test', 'e2e'):
            action, reason = self.attribute('a' * 40, check=check)
            self.assertEqual(action, 'escalate')
            self.assertIn('not marked deterministic', reason)

    def test_several_commits_bisect(self):
        self.assertEqual(self.attribute('a' * 40, commits=3)[0], 'bisect')

    def test_rewritten_history_escalates(self):
        action, reason = self.attribute('a' * 40, status='diverged')
        self.assertEqual(action, 'escalate')
        self.assertIn('is not an ancestor', reason)

    def test_same_commit_green_before_is_a_flake(self):
        self.assertEqual(self.attribute(self.HEAD, status='identical', commits=0),
                         ('flake', f'passed and failed on head {self.HEAD}'))


# Answers each request from plan.json: the first entry whose "METHOD path-prefix" matches
# gives its next [status, body], repeating the last. Status 0 is a dropped connection.
CURL = '''#!/usr/bin/env python3
import json, os, sys
root, args = os.environ["STUB"], sys.argv[1:]
value = lambda flag: args[args.index(flag) + 1] if flag in args else None
url = next(a for a in args if a.startswith("https://api.anthropic.com"))
method = value("-X") or "POST"
call = method + " " + url[len("https://api.anthropic.com"):]
with open(root + "/calls.log", "a") as log:
    log.write(call + (" interrupt" if "user.interrupt" in (value("-d") or "") else "") + "\\n")
with open(root + "/plan.json") as f:
    plan = json.load(f)
for key, replies in plan:
    if call.startswith(key):
        break
else:
    sys.exit("unplanned call: " + call)
status, body = replies.pop(0) if len(replies) > 1 else replies[0]
with open(root + "/plan.json", "w") as f:
    json.dump(plan, f)
if status:
    text = body if isinstance(body, str) else json.dumps(body)
    if value("-o"):
        with open(value("-o"), "w") as f:
            f.write(text)
    else:
        print(text)
if value("-w"):
    print("%03d" % status, end="")
sys.exit(7 if not status else 22 if status >= 400 and "--fail-with-body" in args else 0)
'''


class AgentRun(MergeLoop):
    def run_agent(self, polls, message='done', kind='reland', bundle=True, files_reply=None, gh_exit=0):
        for name in ('setup.sh', 'finish.sh', 'evidence.txt'):
            (self.tmp / name).write_text('')
        (self.tmp / 'meta.json').write_text(json.dumps({'kind': kind, 'check': 'test', 'sha': 'a' * 40, 'pr': '5',
                                                        'evidence': '', 'branch': 'b', 'base_oid': ''}))
        events = {'data': [{'type': 'agent.message', 'content': [{'type': 'text', 'text': message}]},
                           {'type': 'session.status_idle', 'stop_reason': {'type': 'end_turn'}}]}
        files = [{'id': 'out', 'filename': 'work.bundle'}] if bundle else []
        (self.root / 'plan.json').write_text(json.dumps([
            ['POST /v1/files', [[200, {'id': 'f1'}], [200, {'id': 'f2'}], [200, {'id': 'f3'}]]],
            ['POST /v1/sessions/s1/events', [[200, {}]]],
            ['POST /v1/sessions', [[200, {'id': 's1'}]]],
            ['GET /v1/sessions/s1/events', [[200, events]]],
            ['GET /v1/sessions/s1', polls],
            ['GET /v1/files/out/content', [[503, 'overloaded'], [200, 'BUNDLE']]],
            ['GET /v1/files?', files_reply or [[200, {'data': files}]]],
            ['DELETE /v1/files/', [[200, {}]]]]))
        (self.bin / 'curl').write_text(CURL)
        self.stub('sleep', '')
        self.stub('gh', f'printf "%s\\n" "$*" >>"{self.root}/gh.log"; case "$*" in "issue create"*) exit {gh_exit} ;; esac')
        done = self.loop('agent-run', GITHUB_SERVER_URL='https://github.example', GITHUB_REPOSITORY='o/r',
                         GITHUB_RUN_ID='77', STUB=str(self.root), ANTHROPIC_API_KEY='k', REPO_TOKEN='t', MERGE_LOOP_RUNG='4',
                         MERGE_LOOP_AGENT_ID='a', MERGE_LOOP_ENVIRONMENT_ID='e')
        self.calls = (self.root / 'calls.log').read_text().splitlines()
        log = self.root / 'gh.log'
        self.gh = log.read_text() if log.exists() else ''
        return done

    IDLE = [200, {'status': 'idle', 'usage': {'list_cost': {'amount': '120'}}}]
    CLEANUP = [f'DELETE /v1/files/f{i}' for i in (1, 2, 3)]

    def deletes(self):
        return [call for call in self.calls if call.startswith('DELETE')]

    def test_transient_failures_do_not_end_the_poll(self):
        done = self.run_agent([[200, {'status': 'running'}], [529, {'type': 'error'}], [0, ''], [429, 'slow down'], self.IDLE])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual((self.tmp / 'work.bundle').read_text().strip(), 'BUNDLE')
        self.assertEqual(self.deletes(), self.CLEANUP)
        self.assertNotIn('POST /v1/sessions/s1/events interrupt', self.calls)
        self.assertEqual(self.gh, '')
        self.assertEqual(list(self.tmp.glob('api.*')), [])

    def test_lasting_failure_stops_the_session_and_tells_someone(self):
        done = self.run_agent([[500, 'down']])
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(self.calls.count('GET /v1/sessions/s1'), 5)
        self.assertIn('POST /v1/sessions/s1/events interrupt', self.calls)
        self.assertEqual(self.deletes(), self.CLEANUP)
        self.assertIn('issue create', self.gh)

    def test_error_report_links_the_run_and_the_session(self):
        # The session id must survive the end of the poll: here a later request fails.
        done = self.run_agent([self.IDLE], files_reply=[[500, 'secret-api-body']])
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn('POST /v1/sessions/s1/events interrupt', self.calls)
        self.assertIn('https://github.example/o/r/actions/runs/77', self.gh)
        self.assertIn('session s1', self.gh)
        self.assertNotIn('secret-api-body', self.gh)

    def test_failed_report_is_not_posted_again(self):
        done = self.run_agent([self.IDLE], bundle=False, gh_exit=1)
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(self.gh.count('issue create'), 1)
        self.assertEqual(self.deletes(), self.CLEANUP)

    def test_client_error_is_not_retried(self):
        self.assertNotEqual(self.run_agent([[404, 'gone']], kind='conflict').returncode, 0)
        self.assertEqual(self.calls.count('GET /v1/sessions/s1'), 1)
        self.assertIn('pr comment 5', self.gh)
        self.assertNotIn('issue create', self.gh)

    def test_no_bundle_escalates_with_a_shortened_message(self):
        done = self.run_agent([self.IDLE], message='m' * 150_000, bundle=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('produced no change', self.gh)
        self.assertEqual(self.gh.count('issue create'), 1)
        self.assertIn('m' * 2000, self.gh)
        self.assertNotIn('m' * 2001, self.gh)
        self.assertEqual(self.deletes(), self.CLEANUP)


class Sample(MergeLoop):
    def test_full_page_of_merges(self):
        # The listing limit, with titles long enough to overfill one pipe buffer.
        prs = [{'number': i, 'title': f'{i} ' + 'x' * 250, 'url': f'https://example.test/{i}', 'additions': i,
                'deletions': 0, 'reviews': []} for i in range(300)]
        (self.root / 'prs.json').write_text(json.dumps(prs))
        self.stub('gh', f'cat "{self.root}/prs.json"')
        done = self.loop('sample', 5)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stderr.count('- [ ] https://example.test/'), 5)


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

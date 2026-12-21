"""Run fetch-comments.sh against recorded-shape GitHub responses through a stub gh."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / 'skills/pr-babysitter/scripts/fetch-comments.sh'
STUB = '''#!/usr/bin/env bash
case "$*" in
  "auth status") exit 0 ;;
  "api user "*) echo me ;;
  "api graphql "*"c=more-comments"*) cat "$FIXTURES/comments2.json" ;;
  "api graphql "*"c=more-threads"*) cat "$FIXTURES/threads2.json" ;;
  "api graphql "*) cat "$FIXTURES/threads1.json" ;;
  *"/reviews?"*) cat "$FIXTURES/reviews.json" ;;
  *"/issues/"*) cat "$FIXTURES/issue_comments.json" ;;
  *) echo "unexpected gh call: $*" >&2; exit 9 ;;
esac
'''


def comment(number, author, body='Looks off.', hunk='@@ -1 +1 @@'):
    return {'databaseId': number, 'author': {'login': author, '__typename': 'User'}, 'body': body,
            'line': 3, 'startLine': None, 'originalLine': 3, 'originalStartLine': None,
            'diffHunk': hunk, 'outdated': False, 'createdAt': f'2026-01-01T00:00:{number:02d}Z',
            'url': f'https://example.test/{number}', 'replyTo': None,
            'commit': {'oid': 'abc'}, 'originalCommit': {'oid': 'abc'}}


def thread(name, comments, cursor=None):
    return {'id': name, 'isResolved': False, 'isOutdated': False, 'isCollapsed': False,
            'resolvedBy': None, 'subjectType': 'LINE', 'path': 'a.ts', 'line': 3, 'startLine': None,
            'originalLine': 3, 'originalStartLine': None, 'diffSide': 'RIGHT',
            'comments': {'totalCount': len(comments), 'nodes': comments,
                         'pageInfo': {'hasNextPage': bool(cursor), 'endCursor': cursor}}}


def thread_page(threads, cursor=None):
    return {'data': {'repository': {'pullRequest': {'headRefOid': 'abc', 'reviewThreads': {
        'pageInfo': {'hasNextPage': bool(cursor), 'endCursor': cursor}, 'nodes': threads}}}}}


class FetchComments(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / 'gh').write_text(STUB)
        (self.root / 'gh').chmod(0o755)
        self.save('threads1', thread_page([thread('T1', [comment(1, 'ann')])]))
        self.save('reviews', [{'id': 7, 'user': {'login': 'ann'}, 'state': 'COMMENTED', 'commit_id': 'abc',
                               'submitted_at': '2026-01-02T03:04:05Z', 'body': 'Hi'}])
        self.save('issue_comments', [{'id': 8, 'user': {'login': 'ann'}, 'body': 'Hello',
                                      'created_at': '2026-01-03T00:00:00Z', 'updated_at': '2026-01-04T00:00:00Z',
                                      'html_url': 'https://example.test/8'}])

    def save(self, name, data):
        (self.root / f'{name}.json').write_text(json.dumps(data))

    def fetch(self):
        env = dict(os.environ, PATH=f'{self.root}:{os.environ["PATH"]}', FIXTURES=str(self.root),
                   TMPDIR=str(self.root))
        return subprocess.run(['bash', str(SCRIPT), '12', '--repo', 'o/r'], capture_output=True, text=True, env=env)

    def result(self):
        done = self.fetch()
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_rest_timestamps_are_filled(self):
        data = self.result()
        self.assertEqual(data['reviews'][0]['submittedAt'], '2026-01-02T03:04:05Z')
        self.assertEqual(data['issueComments'][0]['createdAt'], '2026-01-03T00:00:00Z')
        self.assertEqual(data['issueComments'][0]['updatedAt'], '2026-01-04T00:00:00Z')
        self.assertTrue(data['issueComments'][0]['wasEdited'])

    def test_large_pull_request_pages_and_merges(self):
        # Each piece passes Linux's 128 KiB cap on a single argument.
        big = 'x' * 140_000
        self.save('threads1', thread_page([thread('T1', [comment(1, 'ann', hunk=big)], 'more-comments')], 'more-threads'))
        self.save('comments2', {'data': {'node': {'comments': {
            'pageInfo': {'hasNextPage': False, 'endCursor': None}, 'nodes': [comment(2, 'me', body=big)]}}}})
        self.save('threads2', thread_page([thread('T2', [comment(3, 'bob')])]))
        self.save('reviews', [{'id': 7, 'user': None, 'state': 'COMMENTED', 'commit_id': 'old',
                               'submitted_at': '2026-01-02T03:04:05Z', 'body': big}])
        data = self.result()
        self.assertEqual([t['id'] for t in data['threads']], ['T1', 'T2'])
        self.assertEqual([c['author'] for c in data['threads'][0]['comments']], ['ann', 'me'])
        self.assertEqual([t['owedReply'] for t in data['threads']], [False, True])
        self.assertEqual(data['counts']['staleReviews'], 1)

    def test_missing_pull_request_is_one_sentence(self):
        self.save('threads1', {'data': {'repository': {'pullRequest': None}}})
        done = self.fetch()
        self.assertEqual((done.returncode, done.stderr), (1, 'PR #12 not found in o/r\n'))
        self.assertEqual(done.stdout, '')

    def test_temp_files_are_removed(self):
        self.result()
        self.assertEqual({p.name for p in self.root.iterdir()},
                         {'gh', 'threads1.json', 'reviews.json', 'issue_comments.json'})


if __name__ == '__main__':
    unittest.main()

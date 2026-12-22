"""Verify the pr-evidence skill: the gate, the block writer, the R2 publisher,
and that the templates it installs agree with each other."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'pr-evidence'
TEMPLATES = SKILL / 'templates'
EVIDENCE = TEMPLATES / 'evidence'
PUBLIC = 'https://evidence.example.com'
HEAD = '8d41c2e0a1b2c3d4e5f60718293a4b5c6d7e8f90'


def load(name):
    spec = importlib.util.spec_from_file_location(f'pr_evidence_{name}', EVIDENCE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_mod = load('check_evidence')
block_mod = load('evidence_block')
publish_mod = load('publish_evidence')

RULES = {**check_mod.DEFAULT_RULES, 'visual': ['web/src/client/*.tsx', 'web/src/client/*.css']}
TEMPLATE_BODY = (TEMPLATES / 'pull_request_template.md').read_text()
UI = [('web/src/client/pages/Editor.tsx', 'modified')]
API = [('web/src/worker/api.ts', 'modified')]
FENCE = '```'


def check(body, files, **kw):
    return check_mod.check(body, files, rules=RULES, **kw)


class FakeServer:
    """A tiny HTTP server that records requests and answers from a handler."""

    def __init__(self, respond):
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _handle(self):
                length = int(self.headers.get('content-length') or 0)
                body = self.rfile.read(length) if length else b''
                outer.requests.append((self.command, self.path, dict(self.headers), body))
                status, payload = respond(self.command, self.path, body)
                data = payload if isinstance(payload, bytes) else json.dumps(payload).encode() if payload is not None else b''
                self.send_response(status)
                self.send_header('content-length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_PUT = do_PATCH = do_POST = _handle

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.server.server_address[1]}'
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class CheckTests(unittest.TestCase):
    def test_untouched_template_and_missing_section_fail(self):
        self.assertIn('empty', check(TEMPLATE_BODY, API)['problems'][0])
        self.assertFalse(check('## Summary\nstuff', API)['ok'])
        self.assertFalse(check(None, API)['ok'])

    def test_prose_alone_is_not_evidence(self):
        result = check('## Evidence\nI tested it and it works.', API)
        self.assertIn('no real evidence', result['problems'][0])

    def test_output_block_passes_a_non_visual_change(self):
        body = f'## Evidence\n{FENCE}\n$ curl -s localhost/api/ideas\n{{"ideas":[]}}\n{FENCE}'
        self.assertTrue(check(body, API)['ok'])
        self.assertFalse(check(f'## Evidence\n{FENCE}\n\n{FENCE}', API)['ok'])

    def test_visual_change_needs_an_image(self):
        self.assertFalse(check(f'## Evidence\n{FENCE}\nok\n{FENCE}', UI)['ok'])
        for image in ('![editor](https://github.com/user-attachments/assets/abc-123)',
                      '<img width="600" src="https://example.com/x.png">',
                      'https://github.com/user-attachments/assets/abc-123',
                      'https://example.com/shot.webp'):
            self.assertTrue(check(f'## Evidence\n{image}', UI)['ok'], image)

    def test_glob_star_crosses_folders(self):
        self.assertTrue(check_mod.matches('web/src/client/a/b/C.tsx', ['web/src/client/*.tsx']))
        self.assertFalse(check_mod.matches('web/src/worker/api.ts', ['web/src/client/*.tsx']))

    def test_bug_fix_needs_a_test_and_its_output(self):
        body = f'## Evidence\n{FENCE}\nFAIL before\nPASS after\n{FENCE}'
        result = check(body, API, title='fix(web): keep draft on save')
        self.assertIn('no test file', ' '.join(result['problems']))
        with_test = API + [('web/test/api.test.ts', 'modified')]
        self.assertTrue(check(body, with_test, title='fix: x')['ok'])
        self.assertFalse(check('## Evidence\n![s](https://x/y.png)', with_test, labels=['Bug'])['ok'])
        removed_test = API + [('web/test/old.test.ts', 'removed')]
        self.assertFalse(check(body, removed_test, title='fix: x')['ok'])

    def test_drafts_and_docs_only_are_skipped(self):
        self.assertTrue(check('', API, draft=True)['skipped'])
        self.assertTrue(check('', [('docs/brief.md', 'modified')])['skipped'])
        self.assertFalse(check('', API + [('README.md', 'modified')])['ok'])

    def test_section_ends_at_next_heading_but_not_inside_code(self):
        body = f'## Evidence\n{FENCE}sh\n# a shell comment\nout\n{FENCE}\n## Notes\n![x](https://x/y.png)'
        section = check_mod.evidence_section(body)
        self.assertIn('# a shell comment', section)
        self.assertNotIn('![x]', section)
        self.assertFalse(check(body, UI)['ok'])

    def test_local_mode_diffs_against_a_base(self):
        repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, repo)
        git = lambda *a: subprocess.run(['git', '-C', str(repo), *a], check=True, capture_output=True)
        git('init', '-q', '-b', 'main')
        git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'base')
        (repo / 'web/src/client').mkdir(parents=True)
        (repo / 'web/src/client/App.tsx').write_text('x')
        git('add', '.')
        git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'ui')
        config = repo / 'config.json'
        config.write_text(json.dumps({'rules': {'visual': ['web/src/client/*']}}))
        body = repo / 'body.md'
        body.write_text(f'## Evidence\n{FENCE}\nok\n{FENCE}')
        run = lambda: subprocess.run([sys.executable, str(EVIDENCE / 'check_evidence.py'), '--body', str(body),
                                      '--base', 'main~1', '--config', str(config)],
                                     cwd=repo, capture_output=True, text=True, env={**os.environ, 'GITHUB_EVENT_PATH': ''})
        result = run()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn('web/src/client/App.tsx', result.stdout)
        body.write_text('## Evidence\n![app](https://x/app.png)')
        self.assertEqual(run().returncode, 0)

    def test_ci_mode_reads_the_live_pr(self):
        pr = {'number': 7, 'title': 'feat: x', 'labels': [], 'draft': False, 'body': TEMPLATE_BODY}

        def respond(method, path, body):
            if '/files' in path:
                return 200, [{'filename': f, 'status': s} for f, s in UI]
            return 200, pr

        server = FakeServer(respond)
        self.addCleanup(server.close)
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        event = tmp / 'event.json'
        event.write_text(json.dumps({'pull_request': {'number': 7, 'body': 'stale copy'}}))
        env = {'GITHUB_EVENT_PATH': str(event), 'GITHUB_REPOSITORY': 'o/r', 'GITHUB_TOKEN': 't',
               'GITHUB_API_URL': server.url, 'GITHUB_STEP_SUMMARY': str(tmp / 'summary.md')}
        config = tmp / 'config.json'
        config.write_text(json.dumps({'rules': {'visual': ['web/src/client/*']}}))
        out = io.StringIO()
        with mock.patch.dict(os.environ, env), redirect_stdout(out):
            self.assertEqual(check_mod.main(['--config', str(config)]), 1)
        self.assertIn('::error title=Missing PR evidence::', out.getvalue())
        self.assertIn('Evidence check: failed', (tmp / 'summary.md').read_text())
        pr['body'] = '## Evidence\n<img src="https://x/a.png">'
        with mock.patch.dict(os.environ, env), redirect_stdout(io.StringIO()):
            self.assertEqual(check_mod.main(['--config', str(config)]), 0)
        self.assertTrue(any(p == '/repos/o/r/pulls/7' for _, p, _, _ in server.requests))


def published(*names, head=HEAD):
    return {'store': 'r2', 'head': head,
            'files': [{'name': n, 'url': f'{PUBLIC}/o/r/br/{head}/abc/{n}'} for n in names]}


class BlockTests(unittest.TestCase):
    def test_only_the_projects_store_is_embedded(self):
        block_mod.parse_published(published('a.png'), PUBLIC)
        for files in ([{'name': 'a.png', 'url': 'https://evil.example/a.png'}],
                      [{'name': 'a.png', 'url': 'https://evidence.example.com.evil.example/a.png'}],
                      [{'name': 'a.png', 'url': f'{PUBLIC}/x" onerror="alert(1).png'}],
                      [{'name': '../a.png', 'url': f'{PUBLIC}/a.png'}],
                      []):
            with self.assertRaises(ValueError):
                block_mod.parse_published({'head': HEAD, 'files': files}, PUBLIC)
        with self.assertRaisesRegex(ValueError, 'different commits'):
            block_mod.parse_published([published('a.png'), published('b.png', head='b' * 40)], PUBLIC)

    def test_before_after_pairs_share_a_row(self):
        head, files = block_mod.parse_published(published(
            'editor-before.png', 'editor-after.png', 'editor-before-dark.png', 'editor-after-dark.png',
            'stack-after.png', 'flow.mp4'), PUBLIC)
        block = block_mod.render(head, files)
        self.assertIn(f'Captured at {HEAD}.', block)
        self.assertRegex(block, r'\| editor \| <img src="[^"]+editor-before\.png"[^|]+\| <img src="[^"]+editor-after\.png"')
        self.assertRegex(block, r'\| editor-dark \| <img [^|]+before-dark\.png"[^|]+\| <img [^|]+after-dark\.png"')
        self.assertRegex(block, r'\*\*stack-after\*\*\n\n<img src="[^"]+stack-after\.png"')
        self.assertRegex(block, r'\[flow\.mp4\]\(https:')
        self.assertTrue(block.startswith(block_mod.START) and block.endswith(block_mod.END))

    def test_block_fills_the_template_and_passes_the_check(self):
        block = block_mod.render(*block_mod.parse_published(published('stack-after.png'), PUBLIC))
        body = block_mod.apply(TEMPLATE_BODY, block)
        self.assertIn('## Summary', body)
        self.assertEqual(body.count(block_mod.START), 1)
        self.assertFalse(check(TEMPLATE_BODY, UI)['ok'])
        self.assertTrue(check(body, UI)['ok'])
        again = block_mod.apply(body, block_mod.render(*block_mod.parse_published(published('ideas-after.png'), PUBLIC)))
        self.assertEqual(again.count(block_mod.START), 1)
        self.assertIn('ideas-after.png', again)
        self.assertNotIn('stack-after.png', again)
        self.assertRegex(block_mod.apply('No sections.', block), r'No sections\.\n\n## Evidence\n\n<!-- evidence:start -->')
        no_markers = '## Evidence\n\nNotes.\n'
        self.assertLess(block_mod.apply(no_markers, block).index(block_mod.START),
                        block_mod.apply(no_markers, block).index('Notes.'))

    def test_ci_mode_writes_the_body_and_reruns_the_check(self):
        state = {'body': TEMPLATE_BODY}

        def respond(method, path, body):
            if method == 'PATCH':
                state['body'] = json.loads(body)['body']
                return 200, {}
            if path.endswith('/rerun'):
                return 201, None
            if '/actions/workflows/pr-evidence.yml/runs' in path:
                return 200, {'workflow_runs': [{'id': 99, 'status': 'completed'}]}
            return 200, {'state': 'open', 'body': state['body'], 'head': {'sha': HEAD, 'repo': {'full_name': 'o/r'}}}

        server = FakeServer(respond)
        self.addCleanup(server.close)
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        config = tmp / 'config.json'
        config.write_text(json.dumps({'r2': {'publicUrl': PUBLIC}}))
        env = {'GITHUB_REPOSITORY': 'o/r', 'GITHUB_TOKEN': 't', 'GITHUB_API_URL': server.url,
               'PR': '7', 'PUBLISHED': json.dumps(published('stack-after.png'))}
        out = io.StringIO()
        with mock.patch.dict(os.environ, env), redirect_stdout(out):
            self.assertEqual(block_mod.main(['--config', str(config)]), 0)
        self.assertIn('Re-ran the evidence check (run 99)', out.getvalue())
        self.assertIn('stack-after.png', state['body'])
        self.assertIn(('POST', '/repos/o/r/actions/runs/99/rerun'), [(m, p) for m, p, _, _ in server.requests])

        env['PUBLISHED'] = json.dumps({'head': HEAD, 'files': [{'name': 'x.png', 'url': 'https://evil.example/x.png'}]})
        out = io.StringIO()
        with mock.patch.dict(os.environ, env), redirect_stdout(out):
            self.assertEqual(block_mod.main(['--config', str(config)]), 1)
        self.assertIn('::error::URL outside', out.getvalue())


class PublishTests(unittest.TestCase):
    CREDS = {'R2_ACCOUNT_ID': 'acct1234', 'R2_ACCESS_KEY_ID': 'key1234', 'R2_SECRET_ACCESS_KEY': 'secretvalue'}

    def setUp(self):
        self.repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo)
        self.git('init', '-q', '-b', 'feature/x')
        (self.repo / '.gitignore').write_text('ev/\n')
        self.git('add', '.')
        self.git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'init')
        (self.repo / 'ev').mkdir()
        (self.repo / 'ev/stack-after.png').write_bytes(b'\x89PNG fake image')
        self.config = self.repo / 'config.json'
        self.config.write_text(json.dumps({'store': 'r2', 'r2': {
            'bucket': 'pr-evidence', 'publicUrl': PUBLIC, 'keyPrefix': 'o/r'}}))
        self.git('add', '.')
        self.git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'config')
        self.server = FakeServer(lambda method, path, body: (200, b''))
        self.addCleanup(self.server.close)

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def run_publish(self, *args, env=None):
        return subprocess.run([sys.executable, str(EVIDENCE / 'publish_evidence.py'), '--config', str(self.config), *args],
                              cwd=self.repo, capture_output=True, text=True,
                              env={**os.environ, **self.CREDS} if env is None else env)

    def test_uploads_under_branch_and_commit_with_a_signature(self):
        result = self.run_publish('--endpoint', self.server.url, 'ev/stack-after.png')
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        head = self.git('rev-parse', 'HEAD')
        self.assertEqual(out['head'], head)
        self.assertEqual(out['branch'], 'feature/x')
        method, path, headers, body = self.server.requests[0]
        headers = {k.lower(): v for k, v in headers.items()}
        self.assertEqual(method, 'PUT')
        self.assertRegex(path, rf'^/pr-evidence/o/r/feature/x/{head}/[0-9a-f]{{32}}/stack-after\.png$')
        self.assertEqual(body, b'\x89PNG fake image')
        self.assertEqual(headers['content-type'], 'image/png')
        self.assertRegex(headers['authorization'], r'^AWS4-HMAC-SHA256 Credential=key1234/\d{8}/auto/s3/aws4_request, '
                                                   r'SignedHeaders=[a-z0-9;-]+, Signature=[0-9a-f]{64}$')
        self.assertEqual(out['files'][0]['url'], PUBLIC + path[len('/pr-evidence'):])

    def test_refuses_what_a_reviewer_could_not_trace(self):
        (self.repo / 'dirty.txt').write_text('x')
        self.assertIn('uncommitted changes', self.run_publish('--endpoint', self.server.url, 'ev/stack-after.png').stderr)
        (self.repo / 'dirty.txt').unlink()
        result = self.run_publish('--commit', 'HEAD~1', '--endpoint', self.server.url, 'ev/stack-after.png')
        self.assertIn('capture again from the commit you publish', result.stderr)
        (self.repo / 'ev/bad name.png').write_bytes(b'x')
        self.assertIn('rename', self.run_publish('--endpoint', self.server.url, 'ev/bad name.png').stderr)
        self.git('checkout', '-q', '--detach')
        self.assertIn('detached HEAD', self.run_publish('--endpoint', self.server.url, 'ev/stack-after.png').stderr)
        self.assertEqual(self.server.requests, [])

    def test_missing_credentials_are_named_never_shown(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith('R2_')}
        env['R2_ACCOUNT_ID'] = 'acct1234'
        result = self.run_publish('--check', env=env)
        report = json.loads(result.stdout)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(report['variables'], {'R2_ACCOUNT_ID': 'present', 'R2_ACCESS_KEY_ID': 'missing',
                                               'R2_SECRET_ACCESS_KEY': 'missing'})
        self.assertNotIn('acct1234', result.stdout)
        result = self.run_publish('--endpoint', self.server.url, 'ev/stack-after.png', env=env)
        self.assertIn('missing credential variables: R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY', result.stderr)
        self.assertEqual(self.server.requests, [])

    def test_upload_errors_name_the_status_without_secrets(self):
        self.server.close()
        failing = FakeServer(lambda m, p, b: (403, b'<Error><Code>AccessDenied</Code><Key>secretvalue</Key></Error>'))
        self.addCleanup(failing.close)
        result = self.run_publish('--endpoint', failing.url, 'ev/stack-after.png')
        self.assertEqual(result.returncode, 1)
        self.assertIn('HTTP 403 (AccessDenied)', result.stderr)
        self.assertNotIn('secretvalue', result.stderr)

    def test_a_project_without_a_store_publishes_nothing(self):
        self.config.write_text(json.dumps({'store': 'none'}))
        self.git('add', '.')
        self.git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'none')
        self.assertIn("store is 'none'", self.run_publish('ev/stack-after.png').stderr)


class TemplateTests(unittest.TestCase):
    def test_workflows_run_the_installed_scripts(self):
        gate = (TEMPLATES / 'workflows/pr-evidence.yml').read_text()
        self.assertIn('pull_request_target:', gate)
        self.assertRegex(gate, r'jobs:\n  evidence:\n    name: evidence\n')
        self.assertNotIn('ref: ${{ github.event.pull_request.head', gate)
        block = (TEMPLATES / 'workflows/evidence-block.yml').read_text()
        self.assertIn('workflow_dispatch:', block)
        self.assertIn('PUBLISHED: ${{ inputs.published }}', block)
        self.assertNotRegex(block, r'run:.*\$\{\{')
        for workflow in (gate, block):
            for script in re.findall(r'python3 \.github/evidence/(\w+\.py)', workflow):
                self.assertTrue((EVIDENCE / script).exists(), script)
            self.assertIn('sparse-checkout: .github/evidence', workflow)
        self.assertTrue((TEMPLATES / 'workflows' / block_mod.CHECK_WORKFLOW).exists())

    def test_template_markers_and_config_match_the_scripts(self):
        self.assertIn(f'{block_mod.START}\n{block_mod.END}', TEMPLATE_BODY)
        config = json.loads((EVIDENCE / 'config.json').read_text())
        self.assertEqual(set(config['rules']), set(check_mod.DEFAULT_RULES))
        self.assertEqual(config['rules']['tests'], check_mod.DEFAULT_RULES['tests'])
        self.assertTrue(set(publish_mod.R2_DEFAULTS) <= set(config['r2']))

    def test_a_screenshot_still_to_attach_does_not_pass(self):
        body = '## Evidence\nCaptured at 8d41c2e\n\nScreenshot to attach: editor-after.png'
        self.assertFalse(check(body, UI)['ok'])
        attached = body.replace('Screenshot to attach: editor-after.png',
                                '<img width="1280" alt="editor-after" src="https://github.com/user-attachments/assets/abc-123" />')
        self.assertTrue(check(attached, UI)['ok'])

    def test_setup_offers_both_stores_and_assumes_neither(self):
        config = json.loads((EVIDENCE / 'config.json').read_text())
        self.assertNotIn(config['store'], ('none', 'r2'))
        section = (TEMPLATES / 'agents-section.md').read_text()
        parts = re.split(r'^### ', section, flags=re.M)
        by_hand = [p for p in parts if p.startswith('Screenshots {{KEEP FOR store none}}')]
        r2 = [p for p in parts if p.startswith('Screenshots {{KEEP FOR store r2}}')]
        self.assertEqual((len(by_hand), len(r2)), (1, 1))
        rest = section.replace(r2[0], '')
        self.assertNotIn('publish_evidence.py', rest)
        self.assertNotIn('evidence-block', rest)

    def test_skill_links_resolve(self):
        for doc in (SKILL / 'SKILL.md', *sorted((SKILL / 'references').glob('*.md'))):
            for link, anchor in re.findall(r'\]\(([^)#]*)(?:#([^)]*))?\)', doc.read_text()):
                if link.startswith('http'):
                    continue
                target = doc.parent / link if link else doc
                self.assertTrue(target.exists(), f'{doc.name}: {link}')
                if anchor:
                    headings = re.findall(r'^#+ (.+)$', target.read_text(), re.M)
                    self.assertIn(anchor, [h.lower().replace(' ', '-') for h in headings], doc.name)

    def test_the_prompt_decides_and_setup_is_one_branch(self):
        text = (SKILL / 'SKILL.md').read_text()
        self.assertRegex(text, r'^---\nname: pr-evidence\n')
        self.assertIn('disable-model-invocation: true', text)
        self.assertIn('references/setup.md', text)
        self.assertNotIn('templates/', text)
        setup = (SKILL / 'references/setup.md').read_text()
        for template in TEMPLATES.rglob('*'):
            if template.is_file() and '__pycache__' not in template.parts:
                self.assertIn(template.name, setup)


if __name__ == '__main__':
    unittest.main()

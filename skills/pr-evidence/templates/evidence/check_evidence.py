#!/usr/bin/env python3
"""Check that a pull request carries evidence before it is ready for review.

Installed by the pr-evidence skill. Rules come from config.json beside this
file. Two modes:

- In GitHub Actions (GITHUB_EVENT_PATH set): reads the live PR and its files
  through the API, prints ::error lines and a step summary, exits 1 on failure.
- Locally: pass the PR description with --body and the changed files with
  --base (diffed against HEAD) or --files, to check before opening the PR.

Standard library only.
"""

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

CONFIG = Path(__file__).with_name('config.json')
HEADING = re.compile(r'^(#{1,6})\s+evidence\b', re.I)
ANY_HEADING = re.compile(r'^(#{1,6})\s')
FENCE = re.compile(r'^\s*(```|~~~)')
COMMENT = re.compile(r'<!--.*?-->', re.S)
IMAGE_PATTERNS = (
    re.compile(r'!\[[^\]]*\]\([^)\s]+[^)]*\)'),
    re.compile(r'<(img|video)\b[^>]*\bsrc=', re.I),
    re.compile(r'https://github\.com/user-attachments/assets/\S+'),
    re.compile(r'https?://\S+\.(png|jpe?g|gif|webp|mp4|mov|webm)(\?\S*)?(?=[\s)"\'>]|$)', re.I),
)
BLOCK = re.compile(r'^\s*(```|~~~)[^\n]*\n(.*?)^\s*\1\s*$', re.M | re.S)
DEFAULT_RULES = {
    'visual': [],
    'tests': ['*/test/*', '*/tests/*', 'test/*', 'tests/*', '*.test.*', '*.spec.*', '*_test.*', '*Tests/*'],
    'exempt': ['*.md', 'docs/*'],
    'fixTitle': r'^fix(\([^)]*\))?!?:',
    'fixLabels': ['bug'],
}


def load_rules(path=CONFIG):
    rules = dict(DEFAULT_RULES)
    if path.exists():
        rules.update(json.loads(path.read_text()).get('rules', {}))
    return rules


def matches(path, globs):
    """fnmatch, where * also crosses folders: web/src/* matches web/src/a/b.tsx."""
    return any(fnmatch.fnmatchcase(path, g) for g in globs)


def evidence_section(body):
    """Text under the first Evidence heading, up to the next heading of the same
    or a higher level, ignoring headings inside code fences; comments removed."""
    lines = (body or '').replace('\r\n', '\n').split('\n')
    start = next((i for i, l in enumerate(lines) if HEADING.match(l.strip())), None)
    if start is None:
        return None
    level = len(HEADING.match(lines[start].strip())[1])
    end, fenced = len(lines), False
    for i in range(start + 1, len(lines)):
        if FENCE.match(lines[i]):
            fenced = not fenced
        heading = not fenced and ANY_HEADING.match(lines[i].strip())
        if heading and len(heading[1]) <= level:
            end = i
            break
    return COMMENT.sub('', '\n'.join(lines[start + 1:end])).strip()


def find_evidence(section):
    images = any(p.search(section or '') for p in IMAGE_PATTERNS)
    output = any(m[2].strip() for m in BLOCK.finditer(section or ''))
    return images, output


def check(body, files, title='', labels=(), draft=False, rules=None):
    """files: [(path, status)], status 'removed' for deleted files.
    Returns {'ok', 'skipped', 'problems'}."""
    rules = rules or DEFAULT_RULES
    result = {'ok': True, 'skipped': None, 'problems': []}
    if draft:
        result['skipped'] = 'Draft PR: evidence is checked when it is marked ready for review.'
        return result
    paths = [p for p, _ in files]
    if paths and all(matches(p, rules['exempt']) for p in paths):
        result['skipped'] = 'Only exempt files changed (docs): no evidence needed.'
        return result
    live = [p for p, status in files if status != 'removed']
    problems = result['problems']
    section = evidence_section(body)
    if section is None:
        problems.append('The PR description has no `## Evidence` section.')
    elif not section:
        problems.append("The `## Evidence` section is empty (template hints don't count).")
    else:
        images, output = find_evidence(section)
        visual = [p for p in live if matches(p, rules['visual'])]
        is_fix = bool(re.search(rules['fixTitle'], (title or '').strip(), re.I)) or any(
            l.lower() in {x.lower() for x in rules['fixLabels']} for l in labels)
        if not images and not output:
            problems.append(
                'The `## Evidence` section has no real evidence: add a screenshot or recording, '
                'or a fenced code block with actual output (a response, a test run, logs).')
        if visual and not images:
            problems.append(
                f"Visual files changed ({', '.join(visual[:5])}): add at least one screenshot "
                'or recording to `## Evidence`.')
        if is_fix:
            if not any(matches(p, rules['tests']) for p in live):
                problems.append(
                    'This is a bug fix but no test file was added or changed: '
                    'add a test that reproduces the bug.')
            if not output:
                problems.append(
                    "Bug fix: paste the reproducing test's output in a fenced code block in "
                    '`## Evidence` (failing before the fix, passing after).')
    result['ok'] = not problems
    return result


# --- GitHub Actions ---------------------------------------------------------

def api(path):
    base = os.environ.get('GITHUB_API_URL', 'https://api.github.com')
    request = urllib.request.Request(base + path, headers={
        'authorization': f"Bearer {os.environ['GITHUB_TOKEN']}",
        'accept': 'application/vnd.github+json',
        'x-github-api-version': '2022-11-28',
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def from_github():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    repo = os.environ['GITHUB_REPOSITORY']
    number = event['pull_request']['number']
    # The live PR, not the event's copy: a re-run sees the current description.
    pr = api(f'/repos/{repo}/pulls/{number}')
    files = []
    for page in range(1, 31):
        batch = api(f'/repos/{repo}/pulls/{number}/files?per_page=100&page={page}')
        files += [(f['filename'], f['status']) for f in batch]
        if len(batch) < 100:
            break
    return dict(body=pr.get('body'), files=files, title=pr.get('title', ''),
                labels=[l['name'] for l in pr.get('labels', [])], draft=pr.get('draft', False))


def changed_files(base):
    out = subprocess.run(['git', 'diff', '--name-status', f'{base}...HEAD'],
                         capture_output=True, text=True, check=True).stdout
    files = []
    for line in out.splitlines():
        status, *names = line.split('\t')
        files.append((names[-1], 'removed' if status.startswith('D') else 'modified'))
    return files


def report(result, ci):
    if result['skipped']:
        print(result['skipped'])
        summary = f"### Evidence check: skipped\n\n{result['skipped']}\n"
    elif result['ok']:
        print('Evidence present.')
        summary = '### Evidence check: passed\n'
    else:
        for problem in result['problems']:
            print(f'::error title=Missing PR evidence::{problem}' if ci else f'- {problem}')
        summary = ('### Evidence check: failed\n\n'
                   + '\n'.join(f'- {p}' for p in result['problems'])
                   + '\n\nEdit the PR description to fix this; the check re-runs on every edit.\n')
    if ci and os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
            f.write(summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--body', type=Path, help='PR description file (local mode)')
    parser.add_argument('--title', default='')
    parser.add_argument('--label', action='append', default=[])
    parser.add_argument('--draft', action='store_true')
    parser.add_argument('--base', help='diff base for changed files, e.g. origin/main')
    parser.add_argument('--files', nargs='*', help='changed files instead of --base')
    parser.add_argument('--config', type=Path, default=CONFIG)
    args = parser.parse_args(argv)
    rules = load_rules(args.config)
    ci = args.body is None and bool(os.environ.get('GITHUB_EVENT_PATH'))
    try:
        if ci:
            pr = from_github()
        elif args.body is not None:
            files = changed_files(args.base) if args.base else [(f, 'modified') for f in args.files or []]
            pr = dict(body=args.body.read_text(), files=files, title=args.title,
                      labels=args.label, draft=args.draft)
        else:
            parser.error('pass --body (local mode), or run in GitHub Actions')
        result = check(rules=rules, **pr)
    except Exception as error:  # noqa: BLE001 - report any failure as the check's error
        print(f'::error::{error}' if ci else f'error: {error}')
        return 1
    report(result, ci)
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())

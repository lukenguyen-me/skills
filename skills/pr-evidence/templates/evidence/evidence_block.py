#!/usr/bin/env python3
"""Write published evidence into a PR body, between marker lines under ## Evidence.

Installed by the pr-evidence skill. Takes the JSON printed by
publish_evidence.py (one object, or a list of them for the same commit) and
embeds only URLs under r2.publicUrl in config.json beside this file.

- In GitHub Actions (the "Evidence block" workflow): PR and PUBLISHED come from
  the environment; it rewrites the PR body, then re-runs the evidence check,
  because a body edit made with GITHUB_TOKEN starts no workflow.
- Locally: evidence_block.py --body body.md published.json  prints the new body.

Standard library only.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

CONFIG = Path(__file__).with_name('config.json')
START = '<!-- evidence:start -->'
END = '<!-- evidence:end -->'
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
UNSAFE_URL = re.compile(r'[\s"\'<>()`\\]')
IMAGE = re.compile(r'\.(png|jpe?g|gif|webp)$', re.I)
HEADING = re.compile(r'^#{1,6}\s+evidence\b', re.I)
CHECK_WORKFLOW = 'pr-evidence.yml'


def parse_published(data, public_url):
    """Validate publish output; only the project's own store may be embedded."""
    items = data if isinstance(data, list) else [data]
    if not items:
        raise ValueError('no publish output given')
    head = items[0].get('head', '')
    if not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        raise ValueError('publish output has no valid head commit')
    prefix = public_url.rstrip('/') + '/'
    files = []
    for item in items:
        if item.get('head') != head:
            raise ValueError(f"captures of different commits ({head[:7]} and {str(item.get('head'))[:7]})")
        for f in item.get('files', []):
            name, url = f.get('name', ''), f.get('url', '')
            if not NAME.match(name):
                raise ValueError(f'bad file name: {name!r}')
            if not isinstance(url, str) or not url.startswith(prefix) or UNSAFE_URL.search(url):
                raise ValueError(f'URL outside {prefix}: {url}')
            files.append({'name': name, 'url': url})
    if not files:
        raise ValueError('publish output has no files')
    return head, files


def _stem(name):
    return name.rsplit('.', 1)[0]


def _media(f):
    if IMAGE.search(f['name']):
        return f'<img src="{f["url"]}" alt="{_stem(f["name"])}" width="480">'
    return f'[{f["name"]}]({f["url"]})'


def render(head, files):
    """Pair <surface>-before[-variant] with <surface>-after[-variant] in one row."""
    by_stem = {_stem(f['name']): f for f in files}
    paired, rows = set(), []
    for f in files:
        m = re.match(r'^(.*)-before(-.*)?$', _stem(f['name']))
        after = m and by_stem.get(f'{m[1]}-after{m[2] or ""}')
        if after:
            rows.append(f'| {m[1]}{m[2] or ""} | {_media(f)} | {_media(after)} |')
            paired.update({f['name'], after['name']})
    lines = [START, f'Captured at {head}.', '']
    if rows:
        lines += ['| | Before | After |', '| --- | --- | --- |', *rows, '']
    for f in files:
        if f['name'] not in paired:
            lines += [f'**{_stem(f["name"])}**', '', _media(f), '']
    return '\n'.join(lines + [END])


def apply(body, block):
    """Replace the block, or put it under the Evidence heading, or add the section."""
    text = (body or '').replace('\r\n', '\n')
    s, e = text.find(START), text.find(END)
    if s != -1 and e > s:
        return text[:s] + block + text[e + len(END):]
    lines = text.split('\n')
    h = next((i for i, l in enumerate(lines) if HEADING.match(l.strip())), None)
    if h is not None:
        return '\n'.join(lines[:h + 1] + ['', block] + lines[h + 1:])
    return f'{text.rstrip()}\n\n## Evidence\n\n{block}\n'


def gh(path, method='GET', data=None):
    base = os.environ.get('GITHUB_API_URL', 'https://api.github.com')
    request = urllib.request.Request(base + path, method=method,
                                     data=None if data is None else json.dumps(data).encode(),
                                     headers={'authorization': f"Bearer {os.environ['GITHUB_TOKEN']}",
                                              'accept': 'application/vnd.github+json',
                                              'x-github-api-version': '2022-11-28'})
    with urllib.request.urlopen(request, timeout=30) as response:
        text = response.read().decode()
    return json.loads(text) if text else None


def run_in_github(public_url):
    repo, number = os.environ['GITHUB_REPOSITORY'], os.environ.get('PR', '')
    if not number.isdigit():
        raise ValueError(f'bad PR number: {number!r}')
    head, files = parse_published(json.loads(os.environ['PUBLISHED']), public_url)
    pr = gh(f'/repos/{repo}/pulls/{number}')
    if pr['state'] != 'open':
        raise ValueError(f"PR #{number} is {pr['state']}")
    if (pr['head'].get('repo') or {}).get('full_name') != repo:
        raise ValueError(f'PR #{number} comes from a fork')
    if pr['head']['sha'] != head:
        print(f"::warning::Captures show {head[:7]} but the PR head is {pr['head']['sha'][:7]}.")
    gh(f'/repos/{repo}/pulls/{number}', 'PATCH', {'body': apply(pr.get('body'), render(head, files))})
    print(f'Evidence block written to PR #{number} ({len(files)} files, {head[:7]}).')
    runs = gh(f"/repos/{repo}/actions/workflows/{CHECK_WORKFLOW}/runs?head_sha={pr['head']['sha']}&per_page=1")
    if not runs.get('workflow_runs'):
        print('No evidence check run for this head yet; it will run on the next PR event.')
        return
    run = runs['workflow_runs'][0]
    for _ in range(24):
        if run['status'] == 'completed':
            break
        time.sleep(5)
        run = gh(f"/repos/{repo}/actions/runs/{run['id']}")
    if run['status'] != 'completed':
        print('::warning::The evidence check is still running; re-run it if it fails.')
        return
    gh(f"/repos/{repo}/actions/runs/{run['id']}/rerun", 'POST')
    print(f"Re-ran the evidence check (run {run['id']}).")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('published', nargs='*', type=Path, help='publish JSON files (local mode)')
    parser.add_argument('--body', type=Path, help='current PR body (local mode); prints the new body')
    parser.add_argument('--config', type=Path, default=CONFIG)
    args = parser.parse_args(argv)
    public_url = json.loads(args.config.read_text())['r2']['publicUrl']
    try:
        if args.body is None:
            run_in_github(public_url)
        else:
            data = [json.loads(p.read_text()) for p in args.published]
            head, files = parse_published(data[0] if len(data) == 1 else data, public_url)
            print(apply(args.body.read_text(), render(head, files)), end='')
        return 0
    except Exception as error:  # noqa: BLE001 - report any failure as the workflow's error
        print(f'::error::{error}' if args.body is None else f'error: {error}', file=sys.stdout if args.body is None else sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Upload PR evidence files to the project's R2 bucket and print their URLs.

Installed by the pr-evidence skill; settings come from config.json beside this
file. Files land at <keyPrefix>/<branch>/<commit>/<random>/<name>: the random
part makes each URL unguessable, and every publish writes new keys, so earlier
links keep working. Prints JSON for evidence_block.py:

  {"store": "r2", "head": <commit>, "branch": ..., "key": ..., "files": [{"name", "url"}]}

  publish_evidence.py --check                    which credentials are set (never their values)
  publish_evidence.py [--commit SHA] FILE ...    publish from a clean tree at SHA (default HEAD)

Standard library only.
"""

import argparse
import datetime
import hashlib
import hmac
import json
import os
import re
import secrets
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CONFIG = Path(__file__).with_name('config.json')
TYPES = {
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif',
    '.webp': 'image/webp', '.mp4': 'video/mp4', '.webm': 'video/webm', '.mov': 'video/quicktime',
}
SAFE_NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
R2_DEFAULTS = {
    'uploadHost': '<account id>.r2.cloudflarestorage.com',
    'accountIdVar': 'R2_ACCOUNT_ID',
    'accessKeyIdVar': 'R2_ACCESS_KEY_ID',
    'secretAccessKeyVar': 'R2_SECRET_ACCESS_KEY',
}
CREDENTIAL_KEYS = ('accountIdVar', 'accessKeyIdVar', 'secretAccessKeyVar')


class EvidenceError(Exception):
    pass


def git(*args, check=True):
    result = subprocess.run(['git', *args], capture_output=True, text=True)
    if check and result.returncode != 0:
        raise EvidenceError(f"git {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout.strip()


def load_config(path):
    if not path.exists():
        raise EvidenceError(f'{path} not found; run the pr-evidence setup')
    config = json.loads(path.read_text())
    if config.get('store') != 'r2':
        raise EvidenceError(f"store is {config.get('store')!r}, not r2: this project publishes no files")
    r2 = {**R2_DEFAULTS, **config.get('r2', {})}
    for key in ('bucket', 'publicUrl', 'keyPrefix'):
        if not r2.get(key):
            raise EvidenceError(f'r2.{key} is not set in {path}')
    return r2


def check_files(paths, max_mb):
    names = set()
    for path in paths:
        if not path.is_file():
            raise EvidenceError(f'not a file: {path}')
        if path.suffix.lower() not in TYPES:
            raise EvidenceError(f'unsupported type {path.suffix}: {path}')
        if not SAFE_NAME.match(path.name):
            raise EvidenceError(f'rename {path.name}: use letters, digits, dot, dash and underscore only')
        if path.stat().st_size > max_mb * 1_000_000:
            raise EvidenceError(f'{path.name} is larger than {max_mb} MB')
        if path.name in names:
            raise EvidenceError(f'duplicate file name: {path.name}')
        names.add(path.name)


def check_head(commit):
    """The captures must show a commit the reviewer can find: a clean tree at that commit."""
    head = git('rev-parse', 'HEAD')
    if git('status', '--porcelain'):
        raise EvidenceError('the working tree has uncommitted changes: commit them, capture again, then publish')
    if commit and git('rev-parse', '--verify', '--quiet', f'{commit}^{{commit}}', check=False) != head:
        raise EvidenceError(f'HEAD is {head[:12]}, not {commit}: capture again from the commit you publish')
    branch = git('symbolic-ref', '--quiet', '--short', 'HEAD', check=False)
    if not branch:
        raise EvidenceError('detached HEAD: check out the PR branch')
    return head, branch


def _hmac(key, text):
    return hmac.new(key, text.encode(), hashlib.sha256).digest()


def sigv4_headers(method, url, headers, payload_hash, key_id, secret, now, region='auto', service='s3'):
    """Return headers with a SigV4 Authorization header for one request."""
    parts = urllib.parse.urlsplit(url)
    amz_date = now.strftime('%Y%m%dT%H%M%SZ')
    day = amz_date[:8]
    signed = {k.lower(): ' '.join(str(v).split()) for k, v in headers.items()}
    signed.update({'host': parts.netloc, 'x-amz-date': amz_date, 'x-amz-content-sha256': payload_hash})
    names = sorted(signed)
    canonical = '\n'.join([method, parts.path or '/', '', ''.join(f'{n}:{signed[n]}\n' for n in names),
                           ';'.join(names), payload_hash])
    scope = f'{day}/{region}/{service}/aws4_request'
    to_sign = '\n'.join(['AWS4-HMAC-SHA256', amz_date, scope, hashlib.sha256(canonical.encode()).hexdigest()])
    key = _hmac(('AWS4' + secret).encode(), day)
    for part in (region, service, 'aws4_request'):
        key = _hmac(key, part)
    signature = hmac.new(key, to_sign.encode(), hashlib.sha256).hexdigest()
    signed['authorization'] = (f'AWS4-HMAC-SHA256 Credential={key_id}/{scope}, '
                               f"SignedHeaders={';'.join(names)}, Signature={signature}")
    return signed


def credentials(r2):
    missing = [r2[k] for k in CREDENTIAL_KEYS if not os.environ.get(r2[k])]
    if missing:
        raise EvidenceError(f"missing credential variables: {', '.join(missing)}")
    return tuple(os.environ[r2[k]] for k in CREDENTIAL_KEYS)


def put_object(url, path, key_id, secret, now):
    body = path.read_bytes()
    headers = sigv4_headers('PUT', url, {
        'content-type': TYPES[path.suffix.lower()],
        'content-length': str(len(body)),
        'cache-control': 'public, max-age=31536000, immutable',
    }, hashlib.sha256(body).hexdigest(), key_id, secret, now)
    headers.pop('host')
    request = urllib.request.Request(url, data=body, method='PUT', headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            response.read()
    except urllib.error.HTTPError as error:
        code = re.search(r'<Code>([^<]+)</Code>', error.read().decode(errors='replace'))
        raise EvidenceError(f"upload of {path.name} failed: HTTP {error.code}{f' ({code[1]})' if code else ''}") from None
    except urllib.error.URLError as error:
        raise EvidenceError(f'upload of {path.name} failed: {error.reason}') from None


def publish(paths, r2, commit=None, endpoint=None, max_mb=10):
    check_files(paths, max_mb)
    head, branch = check_head(commit)
    account_id, key_id, secret = credentials(r2)
    endpoint = (endpoint or 'https://' + r2['uploadHost'].replace('<account id>', account_id)).rstrip('/')
    prefix = '/'.join([r2['keyPrefix'].strip('/'), branch, head, secrets.token_hex(16)])
    now = datetime.datetime.now(datetime.timezone.utc)
    files = []
    for path in paths:
        key = urllib.parse.quote(f'{prefix}/{path.name}', safe='/-_.~')
        put_object(f"{endpoint}/{r2['bucket']}/{key}", path, key_id, secret, now)
        files.append({'name': path.name, 'url': f"{r2['publicUrl'].rstrip('/')}/{key}"})
        print(f'uploaded {path.name}', file=sys.stderr)
    return {'store': 'r2', 'head': head, 'branch': branch, 'key': prefix + '/', 'files': files}


def scrub(text, r2):
    for key in CREDENTIAL_KEYS:
        value = os.environ.get(r2.get(key, ''), '')
        if len(value) >= 4:
            text = text.replace(value, '***')
    return text


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('files', nargs='*', type=Path)
    parser.add_argument('--check', action='store_true', help='report the store and credential variables')
    parser.add_argument('--commit', help='the commit the captures show (default: HEAD)')
    parser.add_argument('--config', type=Path, default=CONFIG)
    parser.add_argument('--endpoint', help='upload endpoint instead of the uploadHost (tests)')
    parser.add_argument('--max-mb', type=float, default=10)
    args = parser.parse_args(argv)
    r2 = {}
    try:
        r2 = load_config(args.config)
        if args.check:
            variables = {r2[k]: 'present' if os.environ.get(r2[k]) else 'missing' for k in CREDENTIAL_KEYS}
            print(json.dumps({'store': 'r2', 'bucket': r2['bucket'], 'publicUrl': r2['publicUrl'],
                              'uploadHost': r2['uploadHost'], 'variables': variables}, indent=2))
            return 0 if all(v == 'present' for v in variables.values()) else 1
        if not args.files:
            parser.error('give the files to publish')
        print(json.dumps(publish(args.files, r2, args.commit, args.endpoint, args.max_mb)))
        return 0
    except EvidenceError as error:
        print(f'error: {scrub(str(error), r2)}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

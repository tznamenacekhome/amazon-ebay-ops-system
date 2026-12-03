"""Manual OAuth preparation/staging only. Never installs production credentials.

Run in a real operator terminal; callback input is hidden. No legacy helper imports.
Only the six buyer read scopes can be added to the current grant.
"""
from __future__ import annotations

import argparse
import ctypes
import datetime as dt
import getpass
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys
from urllib.parse import parse_qs, urlencode, urlsplit

import requests
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
STAGING = ROOT / 'tmp/ebay-buyer-read-auth'
TOKEN_URL = 'https://api.ebay.com/identity/v1/oauth2/token'
PREFIX = 'https://api.ebay.com/oauth/api_scope/'
BUYER_READ = frozenset(PREFIX + 'buy.' + name + '.read' for name in
                       ('order', 'offer', 'commitment', 'return', 'inquiry', 'cancellation'))


class AuthPreparationError(Exception):
    """Only fixed, redacted messages may cross the CLI boundary."""


def fingerprint(value):
    return hashlib.sha256(value.encode('utf8')).hexdigest()


def post_json(url, auth, data):
    try:
        response = requests.post(url, auth=auth, data=data, timeout=30, allow_redirects=False)
        if response.status_code != 200:
            raise AuthPreparationError('OAuth request failed; response suppressed. No credential installed.')
        body = response.json()
        if not isinstance(body, dict) or body.get('error'):
            raise ValueError()
        return body
    except (requests.RequestException, ValueError):
        raise AuthPreparationError('OAuth transport/body failure; details suppressed.') from None


def refresh(auth, refresh_token):
    # No scope parameter: inspect all of the existing grant, not a narrower token.
    body = post_json(TOKEN_URL, auth, {'grant_type': 'refresh_token', 'refresh_token': refresh_token})
    if not body.get('access_token'):
        raise AuthPreparationError('Refresh response missing access token.')
    return body['access_token']


def inspect(auth, token):
    info = post_json(TOKEN_URL + '/introspect', auth,
                     {'token': token, 'token_type_hint': 'access_token'})
    if info.get('active') is not True or not info.get('scope'):
        raise AuthPreparationError('An active grant with explicit scopes is required.')
    if info.get('client_id') != auth[0]:
        raise AuthPreparationError('Introspection did not confirm the expected application.')
    identity_key = 'sub' if info.get('sub') else 'username'
    if not info.get(identity_key):
        raise AuthPreparationError('Introspection did not establish the account identity.')
    return {'scopes': sorted(set(info['scope'].split())), 'identity_key': identity_key,
            'identity_hash': fingerprint(str(info[identity_key])), 'client_hash': fingerprint(auth[0])}


def requested_scopes(current, available):
    missing = BUYER_READ - set(available)
    if missing:
        raise AuthPreparationError('Production keyset lacks required buyer read scopes; obtain eBay enablement first.')
    if not current or PREFIX.rstrip('/') not in current:
        raise AuthPreparationError('Existing full grant is missing its base scope.')
    # Do not include all portal scopes: retain the current grant and add only six reads.
    return sorted(set(current) | BUYER_READ)


def callback_code(callback, expected_state):
    parsed = urlsplit(callback.strip())
    if parsed.scheme != 'https' or not parsed.netloc or parsed.fragment:
        raise AuthPreparationError('Use the complete HTTPS callback URL; raw codes are not accepted.')
    values = parse_qs(parsed.query, keep_blank_values=True)
    if values.get('error') or len(values.get('state', [])) != 1 or len(values.get('code', [])) != 1:
        raise AuthPreparationError('Callback denied, malformed, or missing state/code.')
    if not secrets.compare_digest(values['state'][0], expected_state):
        raise AuthPreparationError('Callback state mismatch; no exchange attempted.')
    if not values['code'][0]:
        raise AuthPreparationError('Callback has no authorization code.')
    # parse_qs decoded once; requests will apply form encoding exactly once.
    return values['code'][0]


def protect(value: bytes) -> bytes:
    """Windows current-user DPAPI; no machine-wide or plaintext fallback."""
    if os.name != 'nt':
        raise AuthPreparationError('Encrypted staging requires Windows current-user DPAPI.')
    from ctypes import wintypes
    class Blob(ctypes.Structure):
        _fields_ = [('cbData', wintypes.DWORD), ('pbData', ctypes.POINTER(ctypes.c_ubyte))]
    buf = ctypes.create_string_buffer(value)
    source = Blob(len(value), ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)))
    dest = Blob()
    dll = ctypes.WinDLL('crypt32', use_last_error=True)
    dll.CryptProtectData.argtypes = [ctypes.POINTER(Blob), wintypes.LPCWSTR, ctypes.c_void_p,
                                     ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    dll.CryptProtectData.restype = wintypes.BOOL
    if not dll.CryptProtectData(ctypes.byref(source), 'MBOP staged eBay refresh', None, None,
                                None, 1, ctypes.byref(dest)):
        raise AuthPreparationError('Windows encrypted staging failed; no plaintext fallback.')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    try:
        return ctypes.string_at(dest.pbData, dest.cbData)
    finally:
        kernel.LocalFree(dest.pbData)


def assert_candidate(info, session):
    for key in ('identity_key', 'identity_hash', 'client_hash'):
        if info[key] != session[key]:
            raise AuthPreparationError('Candidate account/application identity differs or is unverified.')
    if set(info['scopes']) != set(session['requested_scopes']):
        raise AuthPreparationError('Candidate permissions differ: missing old/read scopes or unexpected new permissions.')


def prepare(cfg, available_file):
    available = json.loads(Path(available_file).read_text(encoding='utf8'))
    if not isinstance(available, list) or not all(isinstance(v, str) for v in available):
        raise AuthPreparationError('Available scopes file must be a JSON array of scope strings.')
    # Check enablement before making any token request or producing a consent URL.
    if not BUYER_READ <= set(available):
        raise AuthPreparationError('Production keyset lacks required buyer read scopes; obtain eBay enablement first.')
    auth = (cfg['EBAY_CLIENT_ID'], cfg['EBAY_CLIENT_SECRET'])
    info = inspect(auth, refresh(auth, cfg['EBAY_REFRESH_TOKEN']))
    scopes = requested_scopes(info['scopes'], available)
    state = secrets.token_urlsafe(32)
    session = {**info, 'requested_scopes': scopes, 'state': state, 'consumed': False,
               'runame_hash': fingerprint(cfg['EBAY_RUNAME']), 'created_at': dt.datetime.now(dt.UTC).isoformat()}
    STAGING.mkdir(parents=True, exist_ok=True)
    path = STAGING / ('session-' + secrets.token_hex(8) + '.json')
    with path.open('x', encoding='utf8') as target:
        json.dump(session, target, indent=2)
    url = 'https://auth.ebay.com/oauth2/authorize?' + urlencode({
        'client_id': auth[0], 'redirect_uri': cfg['EBAY_RUNAME'], 'response_type': 'code',
        'scope': ' '.join(scopes), 'state': state, 'prompt': 'login'})
    url_path = path.with_suffix('.authorize.txt')
    with url_path.open('x', encoding='utf8') as target:
        target.write(url)
    return {'session': str(path.relative_to(ROOT)), 'authorization_url_file': str(url_path.relative_to(ROOT)),
            'existing_scope_count': len(info['scopes']), 'added_scopes': sorted(BUYER_READ-set(info['scopes'])),
            'status': 'prepared_only_operator_login_and_consent_required'}


def stage(cfg, session_file):
    path = Path(session_file).resolve()
    if path.parent != STAGING.resolve() or not path.name.startswith('session-') or path.suffix != '.json':
        raise AuthPreparationError('Use only a prepared session under tmp/ebay-buyer-read-auth.')
    session = json.loads(path.read_text(encoding='utf8'))
    age = dt.datetime.now(dt.UTC) - dt.datetime.fromisoformat(session['created_at'])
    if session.get('consumed') or not 0 <= age.total_seconds() <= 1800:
        raise AuthPreparationError('Session consumed or older than 30 minutes; prepare a new session.')
    if not sys.stdin.isatty():
        raise AuthPreparationError('Run stage interactively in an operator terminal; never pass codes as arguments.')
    auth = (cfg['EBAY_CLIENT_ID'], cfg['EBAY_CLIENT_SECRET'])
    baseline = inspect(auth, refresh(auth, cfg['EBAY_REFRESH_TOKEN']))
    if fingerprint(cfg['EBAY_RUNAME']) != session['runame_hash']:
        raise AuthPreparationError('Configured RuName changed since preparation.')
    assert_candidate(baseline, {**session, 'requested_scopes': session['scopes']})
    candidate_file = path.with_suffix('.candidate.dpapi')
    if candidate_file.exists():
        raise AuthPreparationError('A candidate already exists; it will not be overwritten.')
    protect(b'preflight')  # Fail before redeeming a single-use code if DPAPI is unavailable.
    code = callback_code(getpass.getpass('Paste full callback URL (hidden; do not paste in chat): '), session['state'])
    session['consumed'] = True
    path.write_text(json.dumps(session, indent=2), encoding='utf8')
    tokens = post_json(TOKEN_URL, auth, {'grant_type': 'authorization_code', 'code': code,
                                       'redirect_uri': cfg['EBAY_RUNAME']})
    if not tokens.get('refresh_token') or not tokens.get('access_token'):
        raise AuthPreparationError('Exchange missing token material; no production credential installed.')
    # Preserve the candidate separately before validation; it is never promoted here.
    encrypted = protect(json.dumps({'refresh_token': tokens['refresh_token'],
                                    'client_hash': session['client_hash'],
                                    'created_at': dt.datetime.now(dt.UTC).isoformat()}).encode('utf8'))
    with candidate_file.open('xb') as target:
        target.write(encrypted)
    assert_candidate(inspect(auth, tokens['access_token']), session)
    assert_candidate(inspect(auth, refresh(auth, tokens['refresh_token'])), session)
    assert_candidate(inspect(auth, refresh(auth, cfg['EBAY_REFRESH_TOKEN'])),
                     {**session, 'requested_scopes': session['scopes']})
    return {'candidate_file': str(candidate_file.relative_to(ROOT)),
            'status': 'staged_scope_identity_and_refresh_checked_not_installed',
            'old_grant_still_valid': True, 'modern_api_access': 'requires_bounded_read_verification'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    subs.add_parser('prepare').add_argument('--available-scopes-file', required=True)
    subs.add_parser('stage').add_argument('--session', required=True)
    args = parser.parse_args()
    cfg = dotenv_values(ROOT / '.env.local')
    names = ('EBAY_CLIENT_ID', 'EBAY_CLIENT_SECRET', 'EBAY_REFRESH_TOKEN', 'EBAY_RUNAME')
    if any(not cfg.get(name) for name in names):
        raise AuthPreparationError('Missing required local eBay configuration; no values displayed.')
    cfg = {name: cfg[name].strip() for name in names}
    result = prepare(cfg, args.available_scopes_file) if args.command == 'prepare' else stage(cfg, args.session)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    try:
        main()
    except AuthPreparationError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    except (Exception, KeyboardInterrupt):
        print('Preparation/staging interrupted or invalid; raw details suppressed. Production credentials unchanged.', file=sys.stderr)
        sys.exit(1)

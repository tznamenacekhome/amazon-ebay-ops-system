import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from contextlib import ExitStack
from unittest.mock import Mock, patch
from urllib.parse import quote

SPEC = importlib.util.spec_from_file_location('buyer_auth', Path(__file__).resolve().parents[1] / 'scripts/ebay_buyer_read_auth.py')
auth = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(auth)
BASE = auth.PREFIX.rstrip('/')
OLD = [BASE, auth.PREFIX+'sell.fulfillment.readonly', auth.PREFIX+'commerce.identity.readonly',
       auth.PREFIX+'sell.inventory']


class BuyerReadPreparation(unittest.TestCase):
    def test_exact_union_retains_every_old_permission_and_adds_only_six_reads(self):
        # Portal availability may include new write scopes: they must not be requested.
        result = auth.requested_scopes(OLD, list(auth.BUYER_READ) + [auth.PREFIX+'buy.order'])
        self.assertEqual(set(result), set(OLD) | auth.BUYER_READ)
        self.assertNotIn(auth.PREFIX+'buy.order', result)

    def test_each_missing_read_scope_blocks_preparation(self):
        for scope in auth.BUYER_READ:
            with self.subTest(scope=scope), self.assertRaises(auth.AuthPreparationError):
                auth.requested_scopes(OLD, auth.BUYER_READ - {scope})

    def test_full_grant_is_required(self):
        with self.assertRaises(auth.AuthPreparationError):
            auth.requested_scopes(OLD[1:], auth.BUYER_READ)

    def test_unavailable_keyset_makes_no_token_request_or_consent_url(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(auth, 'post_json') as network:
            path = Path(temp)/'available.json'
            path.write_text('[]', encoding='utf8')
            with self.assertRaises(auth.AuthPreparationError):
                auth.prepare({}, path)
            network.assert_not_called()

    def test_refresh_does_not_narrow_original_scope(self):
        with patch.object(auth, 'post_json', return_value={'access_token':'fixture'}) as call:
            self.assertEqual(auth.refresh(('client','secret'),'refresh'), 'fixture')
        self.assertNotIn('scope', call.call_args.args[2])

    def test_callback_state_and_code_decoded_once(self):
        original='v^1.1#a+b%2F'
        callback='https://example.test/accept?code='+quote(original, safe='')+'&state=safe'
        self.assertEqual(auth.callback_code(callback, 'safe'), original)

    def test_reject_callback_denial_duplicate_missing_state_raw_code_and_wrong_state(self):
        for callback in ['v%5E1.1', 'http://example.test/?code=a&state=safe',
                         'https://example.test/?error=denied&state=safe',
                         'https://example.test/?code=a&code=b&state=safe',
                         'https://example.test/?code=a',
                         'https://example.test/?code=a&state=other',
                         'https://example.test/?code=&state=safe']:
            with self.subTest(callback=callback), self.assertRaises(auth.AuthPreparationError):
                auth.callback_code(callback, 'safe')

    def test_candidate_must_preserve_all_permissions_and_account_identity(self):
        expected={'client_hash':'client','identity_hash':'buyer','identity_key':'sub',
                  'requested_scopes':sorted(set(OLD)|auth.BUYER_READ)}
        info={**expected, 'scopes':expected['requested_scopes']}
        auth.assert_candidate(info, expected)
        for change in [{'client_hash':'other'}, {'identity_hash':'other'},
                       {'scopes':list(auth.BUYER_READ)},
                       {'scopes':expected['requested_scopes']+[auth.PREFIX+'buy.order']}]:
            with self.subTest(change=change), self.assertRaises(auth.AuthPreparationError):
                auth.assert_candidate({**info, **change}, expected)

    def test_active_without_identity_or_matching_app_is_not_verified(self):
        valid={'active':True,'scope':' '.join(OLD),'sub':'buyer','client_id':'client'}
        for values in [{**valid,'active':False}, {**valid,'sub':None}, {**valid,'client_id':'other'}]:
            with self.subTest(values=values), patch.object(auth, 'post_json', return_value=values):
                with self.assertRaises(auth.AuthPreparationError): auth.inspect(('client','secret'),'token')

    def test_opaque_network_errors_do_not_echo_token_or_raw_response(self):
        response=Mock(status_code=400, text='SENSITIVE fixture refresh code secret')
        with patch.object(auth.requests, 'post', return_value=response):
            with self.assertRaises(auth.AuthPreparationError) as result:
                auth.post_json(auth.TOKEN_URL, ('client','SENSITIVE'), {'code':'SENSITIVE'})
        self.assertNotIn('SENSITIVE', str(result.exception))
        response.json.assert_not_called()

    def test_no_http_redirects_for_credentials(self):
        with patch.object(auth.requests, 'post', return_value=Mock(status_code=200,json=lambda:{})) as call:
            auth.post_json(auth.TOKEN_URL, ('a','b'),{})
        self.assertFalse(call.call_args.kwargs['allow_redirects'])

    def test_prepared_url_is_union_only_and_contains_no_token(self):
        cfg={'EBAY_CLIENT_ID':'fixture-client','EBAY_CLIENT_SECRET':'SECRET',
             'EBAY_REFRESH_TOKEN':'REFRESH','EBAY_RUNAME':'fixture-runame'}
        info={'scopes':OLD,'identity_key':'sub','identity_hash':'buyer','client_hash':auth.fingerprint('fixture-client')}
        with tempfile.TemporaryDirectory() as temp:
            available=Path(temp)/'available.json'
            available.write_text(json.dumps(sorted(auth.BUYER_READ)),encoding='utf8')
            with patch.object(auth, 'ROOT', Path(temp)), patch.object(auth,'STAGING',Path(temp)/'tmp'), \
                 patch.object(auth, 'refresh', return_value='ACCESS'), patch.object(auth,'inspect',return_value=info):
                result=auth.prepare(cfg, available)
            url=(Path(temp)/result['authorization_url_file']).read_text(encoding='utf8')
            values=auth.parse_qs(auth.urlsplit(url).query)
            self.assertEqual(set(values['scope'][0].split()), set(OLD)|auth.BUYER_READ)
            for secret in ('SECRET','REFRESH','ACCESS'):
                self.assertNotIn(secret,url)
                self.assertNotIn(secret,json.dumps(result))

    def exercise_stage(self, temp, *, changed_identity=False, old_grant_failed=False, valid_state=True):
        cfg={'EBAY_CLIENT_ID':'fixture-client','EBAY_CLIENT_SECRET':'fixture-secret',
             'EBAY_REFRESH_TOKEN':'fixture-old-refresh','EBAY_RUNAME':'fixture-runame'}
        info={'scopes':OLD,'identity_key':'sub','identity_hash':'buyer','client_hash':auth.fingerprint('fixture-client')}
        session={**info,'requested_scopes':sorted(set(OLD)|auth.BUYER_READ),'state':'fixture-state',
                 'consumed':False,'runame_hash':auth.fingerprint(cfg['EBAY_RUNAME']),
                 'created_at':auth.dt.datetime.now(auth.dt.UTC).isoformat()}
        path=Path(temp)/'session-fixture.json'
        path.write_text(json.dumps(session),encoding='utf8')
        candidate={**info,'scopes':session['requested_scopes']}
        if changed_identity: candidate['identity_hash']='wrong-account'
        inspections=[info,candidate,candidate,info]
        if old_grant_failed: inspections[-1]=auth.AuthPreparationError('Old grant unavailable.')
        callback='https://example.test/?code=fixture-secret-code&state='+('fixture-state' if valid_state else 'other')
        with ExitStack() as stack:
            stack.enter_context(patch.object(auth,'ROOT',Path(temp)))
            stack.enter_context(patch.object(auth,'STAGING',Path(temp)))
            stack.enter_context(patch.object(auth.sys.stdin,'isatty',return_value=True))
            stack.enter_context(patch.object(auth.getpass,'getpass',return_value=callback))
            stack.enter_context(patch.object(auth,'protect',return_value=b'encrypted-fixture'))
            stack.enter_context(patch.object(auth,'refresh',return_value='fixture-access'))
            stack.enter_context(patch.object(auth,'inspect',side_effect=inspections))
            post=stack.enter_context(patch.object(auth,'post_json',return_value={
                'refresh_token':'fixture-new-refresh','access_token':'fixture-new-access'}))
            if changed_identity or old_grant_failed or not valid_state:
                with self.assertRaises(auth.AuthPreparationError): auth.stage(cfg,path)
                if not valid_state: post.assert_not_called()
                result=None
            else:
                result=auth.stage(cfg,path)
        return path,result

    def test_staging_keeps_candidate_separate_consumes_session_and_never_installs(self):
        with tempfile.TemporaryDirectory() as temp:
            path,result=self.exercise_stage(temp)
            self.assertTrue(json.loads(path.read_text())['consumed'])
            self.assertEqual(path.with_suffix('.candidate.dpapi').read_bytes(),b'encrypted-fixture')
            self.assertEqual(result['modern_api_access'],'requires_bounded_read_verification')
            self.assertTrue(result['old_grant_still_valid'])
            self.assertFalse((Path(temp)/'.env.local').exists())
            for secret in ('fixture-new-refresh','fixture-new-access','fixture-secret-code'):
                self.assertNotIn(secret,json.dumps(result))
                self.assertNotIn(secret,path.read_text())

    def test_wrong_account_candidate_is_quarantined_not_successful(self):
        with tempfile.TemporaryDirectory() as temp:
            path,result=self.exercise_stage(temp,changed_identity=True)
            self.assertIsNone(result)
            self.assertTrue(path.with_suffix('.candidate.dpapi').exists())

    def test_old_grant_failure_prevents_success_even_when_new_token_validates(self):
        with tempfile.TemporaryDirectory() as temp:
            _,result=self.exercise_stage(temp,old_grant_failed=True)
            self.assertIsNone(result)

    def test_bad_state_does_not_consume_session_or_exchange_code(self):
        with tempfile.TemporaryDirectory() as temp:
            path,_=self.exercise_stage(temp,valid_state=False)
            self.assertFalse(json.loads(path.read_text())['consumed'])
            self.assertFalse(path.with_suffix('.candidate.dpapi').exists())

    @unittest.skipUnless(os.name == 'nt','Windows current-user DPAPI')
    def test_dpapi_encrypts_dummy_token_without_plaintext_fallback(self):
        clear=b'fixture-only-not-a-production-credential'
        protected=auth.protect(clear)
        self.assertGreater(len(protected),len(clear))
        self.assertNotIn(clear,protected)
        self.assertNotEqual(protected,clear)


if __name__=='__main__':
    unittest.main()

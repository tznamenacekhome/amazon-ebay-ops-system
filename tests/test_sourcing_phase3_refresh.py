import json
import unittest
from unittest.mock import Mock,patch
from datetime import datetime,timezone
from decimal import Decimal
from sourcing_phase3_refresh import exact_json,calendar_window

class RefreshTransportTests(unittest.TestCase):
    def test_fresh_offer_history_recaptures_guard_before_existing_row_write(self):
        import sourcing_phase3_refresh as refresh
        rpc=Mock(side_effect=[[{'protected':None,'hash':'before','state':{},'candidate':{}}],
            [{'protected':None,'hash':'after','state':{'fresh':True},'candidate':{}}],[{'result':'written'}]])
        scored={'status':'open','opportunity_type':'best_offer','profit':10,'roi_percent':50,
                'matching_diagnostics_json':{},'ai_flags':[]}
        with patch.object(refresh,'Rpc',return_value=rpc),patch.object(refresh,'evaluate_capture',return_value=scored),\
             patch('sourcing_common.get_supabase_client'),patch('ebay_offer_history.demand_history',return_value={'status':'fresh'}):
            self.assertEqual(refresh.refresh_existing('id')['result'],'written')
        write=rpc.call_args.args[1]['p_rows'][0]
        self.assertEqual(write['hash'],'after');self.assertEqual(write['state'],{'fresh':True})

    def test_offer_refresh_failure_is_advisory_and_preserves_existing_guard(self):
        import sourcing_phase3_refresh as refresh
        rpc=Mock(side_effect=[[{'protected':None,'hash':'guard','state':{},'candidate':{}}],[{'result':'written'}]])
        scored={'status':'open','opportunity_type':'best_offer','profit':10,'roi_percent':50,
                'matching_diagnostics_json':{},'ai_flags':[]}
        with patch.object(refresh,'Rpc',return_value=rpc),patch.object(refresh,'evaluate_capture',return_value=scored),\
             patch('sourcing_common.get_supabase_client'),patch('ebay_offer_history.demand_history',return_value={'status':'unresolved'}):
            refresh.refresh_existing('id')
        write=rpc.call_args.args[1]['p_rows'][0]
        self.assertEqual(write['hash'],'guard');self.assertEqual(write['patch']['status'],'open')
        self.assertNotIn('offer_history_pending',write['patch']['matching_diagnostics_json'])
        self.assertIn('offer_history_warning',write['patch']['matching_diagnostics_json'])

    def test_exact_decimal_transport(self):
        value={'x':Decimal('12345678901234567890.123456789'),'zero':Decimal('-0.00'),'null':None,'bool':False}
        self.assertEqual(value,json.loads(exact_json(value),parse_float=Decimal))

    def test_calendar_window(self):
        window=calendar_window(datetime(2026,9,14,6,tzinfo=timezone.utc))
        self.assertEqual('2026-08-15T07:00:00+00:00',window['startInclusive'])
        self.assertEqual(30,window['calendarDays'])

    def test_nonfinite_rejected(self):
        for value in [float('nan'),Decimal('Infinity')]:
            with self.assertRaises(ValueError):exact_json(value)

"""Synthetic partial/async event-contract acceptance; no broker requests."""
import unittest
from operator_strategy.adapter_events import reconcile_events
from phase7.simulator import Blocked


def intent():
    return dict(account='FIXTURE-DEMO-001',server='OFFLINE-FIXTURE-SERVER',symbol='TESTCFD',
                client_id='SIM-EVENT-FIXTURE',side=1,requested_lots='0.03')


def event(seq,status,filled,**changes):
    e={**intent(),'sequence':seq,'event_id':'EVENT_'+str(seq),'status':status,'cumulative_lots':filled}
    e.update(changes);return e


class AdapterEvents(unittest.TestCase):
    def test_no_ack_remains_unknown_and_never_retries(self):
        r=reconcile_events(intent(),())
        self.assertEqual(r['status'],'UNKNOWN');self.assertTrue(r['reconciliation_required'])
        self.assertFalse(r['submission_retry_allowed']);self.assertFalse(r['execution_authority'])

    def test_ack_partial_full_and_exact_replay(self):
        a=event(1,'ACK','0');p=event(2,'PARTIAL','0.01');f=event(3,'FILLED','0.03')
        r=reconcile_events(intent(),(a,p,p,f,f))
        self.assertEqual(r['confirmed_filled_lots'],'0.03');self.assertEqual(r['unique_events'],3)
        self.assertFalse(r['reconciliation_required']);self.assertTrue(r['risk_reduction_review_required'])

    def test_partial_exposure_not_mistaken_for_rejection(self):
        r=reconcile_events(intent(),(event(1,'PARTIAL','0.01'),))
        self.assertEqual(r['unresolved_lots'],'0.02');self.assertTrue(r['reconciliation_required'])
        self.assertFalse(r['submission_retry_allowed'])

    def test_async_rejection_with_zero_fills(self):
        r=reconcile_events(intent(),(event(1,'ACK','0'),event(2,'REJECTED','0')))
        self.assertEqual(r['status'],'REJECTED');self.assertEqual(r['confirmed_filled_lots'],'0')
        self.assertFalse(r['execution_authority'])

    def test_cancel_keeps_already_filled_exposure_visible(self):
        r=reconcile_events(intent(),(event(1,'PARTIAL','0.01'),event(2,'CANCELLED','0.01')))
        self.assertEqual(r['confirmed_filled_lots'],'0.01');self.assertEqual(r['unresolved_lots'],'0')
        self.assertTrue(r['risk_reduction_review_required'])

    def test_sequence_gap_requires_independent_reconciliation_even_after_full_fill(self):
        r=reconcile_events(intent(),(event(2,'FILLED','0.03'),))
        self.assertTrue(r['sequence_gap']);self.assertTrue(r['reconciliation_required'])

    def test_conflicting_replay_rejected(self):
        with self.assertRaises(Blocked):reconcile_events(intent(),(event(1,'ACK','0'),event(1,'REJECTED','0')))

    def test_regressing_or_overfilled_quantity_rejected(self):
        for amount in ('0','0.04','0.015','NaN'):
            with self.subTest(amount=amount),self.assertRaises(ValueError):
                reconcile_events(intent(),(event(1,'PARTIAL','0.02'),event(2,'PARTIAL',amount)))

    def test_identity_side_volume_and_symbol_mismatch_rejected(self):
        for key,value in [('account','OTHER'),('server','VantageMarkets-Demo'),('symbol','EURUSD'),('side',-1),('requested_lots','0.10')]:
            with self.subTest(key=key),self.assertRaises(Blocked):
                reconcile_events(intent(),(event(1,'ACK','0',**{key:value}),))

    def test_late_fill_after_cancel_is_quarantined_not_silently_accepted(self):
        with self.assertRaises(Blocked):reconcile_events(intent(),(event(1,'CANCELLED','0'),event(2,'FILLED','0.03')))

    def test_unknown_status_or_malformed_event_rejected(self):
        for row in (event(1,'LIVE_AUTHORIZED','0'),event(True,'ACK','0'),event(1,'ACK','0',password='FORBIDDEN')):
            with self.subTest(row=row),self.assertRaises(Blocked):reconcile_events(intent(),(row,))

    def test_terminal_quantity_inconsistency_rejected(self):
        for status,amount in [('FILLED','0.01'),('REJECTED','0.01'),('ACK','0.01')]:
            with self.subTest(status=status),self.assertRaises(Blocked):reconcile_events(intent(),(event(1,status,amount),))

if __name__=='__main__':unittest.main()

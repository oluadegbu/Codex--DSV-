from dataclasses import replace
import tempfile
from pathlib import Path
import unittest
from phase7.simulator import Blocked
from phase7.test_simulator import T
from operator_strategy.snapshots import Deal,Position,Snapshot,reconcile_snapshot,apply_snapshot
from operator_strategy.fill_replay import FillReplay
from operator_strategy.test_adapter_events import intent,event

OWNER='a'*64

def deal(effect='ENTRY',qty='.01',name='D1',side=1,**kw):
    d=Deal(name,intent()['client_id'],'P1',effect,side,qty,'100.03','.005',T,OWNER)
    return replace(d,**kw)

def snapshot(**kw):
    d=deal();p=Position('P1',intent()['client_id'],1,'.01','100.03','99.92','100.40',OWNER)
    s=Snapshot(1,T,intent()['account'],intent()['server'],'TESTCFD','.02','100','100.02',(d,),(p,))
    return replace(s,**kw)


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'fill'
        self.r=FillReplay(self.path,intent(),initialize=True,owner_digest=OWNER);self.r.apply(event(1,'PARTIAL','.01'))
    def tearDown(self):self.r.close();self.tmp.cleanup()
    def test_partial_fill_reconciles_all_three_views_without_entry_authority(self):
        r=apply_snapshot(self.r,snapshot(),OWNER,T)
        self.assertEqual(r['open_lots'],'0.01');self.assertIn('UNFILLED_RESERVATION_RISK_NOT_CERTIFIED',r['problems'])
        self.assertFalse(r['execution_authority'])
    def test_cancelled_remainder_keeps_owned_position(self):
        self.r.apply(event(2,'CANCELLED','.01'))
        r=apply_snapshot(self.r,snapshot(remaining_lots='0'),OWNER,T)
        self.assertEqual(r['decision'],'CONSISTENT_FIXTURE_EVIDENCE');self.assertFalse(r['flat_evidence_in_fixture_model'])
    def test_missing_stop_flags_unprotected_partial_fill(self):
        s=snapshot();p=replace(s.positions[0],stop=None)
        r=apply_snapshot(self.r,replace(s,positions=(p,)),OWNER,T)
        self.assertIn('UNPROTECTED_FILLED_EXPOSURE',r['problems']);self.assertIsNone(r['modeled_open_risk'])
    def test_wrong_owner_foreign_position_and_missing_deals_block(self):
        for s in (snapshot(deals=()),snapshot(positions=()),snapshot(deals=(deal(owner_digest='b'*64),)),snapshot(positions=(replace(snapshot().positions[0],owner_digest='b'*64),))):
            with self.subTest(s=s),self.assertRaises(Blocked):apply_snapshot(self.r,s,OWNER,T)
    def test_stale_future_wrong_account_and_remaining_mismatch(self):
        for s in (snapshot(timestamp_ms=T-5001),snapshot(timestamp_ms=T+1),snapshot(account='OTHER'),snapshot(remaining_lots='.01')):
            with self.subTest(s=s),self.assertRaises(Blocked):apply_snapshot(self.r,s,OWNER,T)
    def test_duplicate_snapshot_is_idempotent_and_restart_persists(self):
        s=snapshot();r=apply_snapshot(self.r,s,OWNER,T);chain=self.r.store.verify()
        self.assertEqual(apply_snapshot(self.r,s,OWNER,T),r);self.assertEqual(self.r.store.verify(),chain)
        self.r.close();self.r=FillReplay(self.path,intent(),owner_digest=OWNER);self.assertEqual(apply_snapshot(self.r,s,OWNER,T),r)
    def test_snapshot_sequence_or_scope_conflict_rolls_back(self):
        apply_snapshot(self.r,snapshot(),OWNER,T);chain=self.r.store.verify()
        for s in (snapshot(bid='99.99'),snapshot(sequence=0)):
            with self.subTest(s=s),self.assertRaises(Blocked):apply_snapshot(self.r,s,OWNER,T)
        self.assertEqual(self.r.store.verify(),chain)
    def test_duplicate_deals_or_unmatched_position_average_rejected(self):
        s=snapshot()
        for bad in (replace(s,deals=(deal(),deal())),replace(s,positions=(replace(s.positions[0],entry='101'),))):
            with self.subTest(s=bad),self.assertRaises(Blocked):apply_snapshot(self.r,bad,OWNER,T)
    def test_modeled_risk_breach_requires_protection_or_reduction_review(self):
        r=apply_snapshot(self.r,snapshot(),OWNER,T,max_risk='.01')
        self.assertIn('MODELED_OPEN_RISK_BREACH',r['problems'])
    def test_closed_deals_and_cancelled_order_supply_only_fixture_flat_evidence(self):
        self.r.apply(event(2,'CANCELLED','.01'))
        s=snapshot(remaining_lots='0',deals=(deal(),deal('EXIT',name='D2',side=-1)),positions=())
        r=apply_snapshot(self.r,s,OWNER,T)
        self.assertTrue(r['flat_evidence_in_fixture_model']);self.assertFalse(r['broker_flat_independently_verified'])
    def test_exit_before_entry_and_gap_not_flat(self):
        with self.assertRaises(Blocked):apply_snapshot(self.r,snapshot(deals=(deal('EXIT',name='D2',side=-1),deal())),OWNER,T)
        self.r.apply(event(3,'CANCELLED','.01'))
        s=snapshot(remaining_lots='0',deals=(deal(),deal('EXIT',name='D2',side=-1)),positions=())
        r=apply_snapshot(self.r,s,OWNER,T)
        self.assertFalse(r['flat_evidence_in_fixture_model']);self.assertIn('EVENT_SEQUENCE_GAP',r['problems'])
    def test_new_entry_after_partial_exit_is_quarantined_not_averaged_incorrectly(self):
        self.r.apply(event(2,'FILLED','.03'))
        ds=(deal(price='100'),deal('EXIT',name='D2',side=-1),deal(qty='.02',name='D3'))
        p=replace(snapshot().positions[0],lots='.02',entry='100.02')
        with self.assertRaises(Blocked):apply_snapshot(self.r,snapshot(remaining_lots='0',deals=ds,positions=(p,)),OWNER,T)
    def test_reported_cost_mismatch_cannot_be_consistent_risk_evidence(self):
        s=snapshot(deals=(deal(commission='100'),))
        r=apply_snapshot(self.r,s,OWNER,T)
        self.assertIn('REPORTED_COMMISSION_CONTRACT_MISMATCH',r['problems'])
    def test_original_owner_cannot_be_rebound_on_restart(self):
        with self.assertRaises(Blocked):FillReplay(self.path,intent(),owner_digest='b'*64)
    def test_legacy_event_only_replay_cannot_adopt_snapshot_owner(self):
        old=FillReplay(Path(self.tmp.name)/'legacy',intent(),initialize=True)
        try:
            old.apply(event(1,'PARTIAL','.01'))
            with self.assertRaises(Blocked):apply_snapshot(old,snapshot(),OWNER,T)
        finally:old.close()
    def test_spread_breach_is_not_healthy_execution_evidence(self):
        r=apply_snapshot(self.r,snapshot(ask='100.10'),OWNER,T)
        self.assertIn('SPREAD_EXCEEDS_HARD_FIXTURE_LIMIT',r['problems'])

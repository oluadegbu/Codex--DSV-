from dataclasses import replace
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from phase7.simulator import Blocked
from operator_strategy.fill_replay import FillReplay
from operator_strategy.test_adapter_events import intent,event
from operator_strategy.snapshots import Deal,Position,Snapshot
from execution_lab.cancellation import CancelReview
from execution_lab.inventory import Inventory,Fill
from execution_lab.watchdog import Watchdog
from execution_lab.economics import convert,FX
from execution_lab.facade import SafetyFacade,Scope,Frame

T=1735776000000
OWNER='a'*64
SCOPE='b'*64

class FacadeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.r=FillReplay(self.root/'r',intent(),initialize=True,owner_digest=OWNER)
        self.c=CancelReview(self.root/'c',self.r,initialize=True)
        self.i=Inventory(self.root/'i','NETTING',(OWNER,),initialize=True)
        self.w=Watchdog(self.root/'w',initialize=True)
        self.scope=Scope(SCOPE,OWNER,T,T+60000)
        self.g=SafetyFacade(self.root/'g',self.scope,self.c,self.i,self.r,self.w,initialize=True)
    def tearDown(self):
        self.g.close();self.w.close();self.i.close();self.c.close();self.r.close();self.tmp.cleanup()
    def frame(self,seq=1,at=T,**kw):
        return replace(Frame(seq,at,SCOPE,OWNER,self.g.heads(),'100','100.02','1000','0','0',(),at),**kw)
    def cancel_zero(self):self.c.observe(event(1,'CANCELLED','0'))
    def open_position(self):
        self.c.observe(event(1,'FILLED','.03'))
        self.i.apply(Fill('D1','P1','TESTCFD',OWNER,1,'.03','100.03','.015',T))
    def snapshot(self,seq=1,at=T,*,flat=False,stop='99.92'):
        deals=(Deal('D1',intent()['client_id'],'P1','ENTRY',1,'.03','100.03','.015',T,OWNER),)
        positions=(Position('P1',intent()['client_id'],1,'.03','100.03',stop,'100.40',OWNER),)
        if flat:
            deals+=(Deal('D2',intent()['client_id'],'P1','EXIT',-1,'.03','100.03','.015',T,OWNER),);positions=()
        return Snapshot(seq,at,intent()['account'],intent()['server'],'TESTCFD','0','100','100.02',deals,positions)

    def test_two_correlated_empty_snapshots_prove_fixture_flat_only(self):
        self.cancel_zero();self.assertFalse(self.g.evaluate(self.frame(),T)['fixture_flat_evidence'])
        result=self.g.evaluate(self.frame(2,T+1000),T+1000)
        self.assertTrue(result['fixture_flat_evidence']);self.assertFalse(result['broker_flat_verified']);self.assertFalse(result['execution_authority'])
    def test_exact_replay_does_not_count_as_fresh_sample(self):
        self.cancel_zero();f=self.frame();self.g.evaluate(f,T);chain=self.w.store.verify()
        r=self.g.evaluate(f,T+1000);self.assertFalse(r['fresh_evidence']);self.assertFalse(r['fixture_flat_evidence']);self.assertEqual(self.w.store.verify(),chain)
    def test_clock_cannot_regress_after_an_exact_replay(self):
        self.cancel_zero();f=self.frame();self.g.evaluate(f,T);self.g.evaluate(f,T+4000)
        with self.assertRaises(Blocked):self.g.evaluate(self.frame(2,T+1000),T+1500)
    def test_expired_replay_fails_scope_and_latches(self):
        self.cancel_zero();f=self.frame();self.g.evaluate(f,T)
        with self.assertRaises(Blocked):self.g.evaluate(f,T+60001)
        self.assertTrue(self.g.store.get('state')['halted'])
    def test_unknown_order_cannot_be_hidden_by_empty_inventory(self):
        r=self.g.evaluate(self.frame(),T)
        self.assertTrue(r['halted']);self.assertIn('CANCELLATION_OR_ORDER_UNRESOLVED',r['issues']);self.assertFalse(r['fixture_flat_evidence'])
    def test_mixed_owner_scope_or_journal_heads_rejected(self):
        self.cancel_zero()
        for f in (self.frame(owner='c'*64),self.frame(scope_digest='d'*64),self.frame(source_heads=('0'*64,)*3)):
            with self.subTest(f=f),self.assertRaises(Blocked):self.g.evaluate(f,T)
    def test_coherent_owned_position_is_observed_without_authority(self):
        self.open_position();r=self.g.evaluate(self.frame(position_snapshot=self.snapshot()),T)
        self.assertEqual(r['issues'],[]);self.assertFalse(r['fixture_flat_evidence']);self.assertFalse(r['execution_authority'])
    def test_open_fill_requires_fresh_position_linkage(self):
        self.open_position();r=self.g.evaluate(self.frame(),T)
        self.assertTrue(r['halted']);self.assertIn('FRESH_ORDER_DEAL_POSITION_LINKAGE_REQUIRED',r['issues'])
    def test_missing_protection_is_not_healthy_combined_evidence(self):
        self.open_position();r=self.g.evaluate(self.frame(position_snapshot=self.snapshot(stop=None)),T)
        self.assertIn('UNPROTECTED_FILLED_EXPOSURE',r['issues']);self.assertTrue(r['halted'])
    def test_per_trade_risk_cap_is_not_replaced_by_larger_open_risk_cap(self):
        self.open_position();r=self.g.evaluate(self.frame(position_snapshot=self.snapshot(stop='99.54')),T)
        self.assertIn('MODELED_OPEN_RISK_BREACH',r['issues']);self.assertTrue(r['halted'])
    def test_mismatched_order_inventory_quantities_rejected(self):
        self.open_position();p=self.snapshot();p=replace(p,positions=(replace(p.positions[0],lots='.02'),))
        with self.assertRaises(Blocked):self.g.evaluate(self.frame(position_snapshot=p),T)
    def test_close_requires_deal_linkage_before_flat_evidence(self):
        self.open_position();self.i.apply(Fill('D2','P1','TESTCFD',OWNER,-1,'.03','100.03','.015',T))
        r=self.g.evaluate(self.frame(),T);self.assertTrue(r['halted']);self.assertFalse(r['fixture_flat_evidence'])
        r=self.g.evaluate(self.frame(2,T+1000,position_snapshot=self.snapshot(2,T+1000,flat=True)),T+1000)
        self.assertTrue(r['halted'])  # prior safety halt is never erased by later evidence
    def test_closed_deals_can_supply_linked_fixture_flat_observations(self):
        self.open_position();self.i.apply(Fill('D2','P1','TESTCFD',OWNER,-1,'.03','100.03','.015',T))
        self.g.evaluate(self.frame(position_snapshot=self.snapshot(flat=True)),T)
        r=self.g.evaluate(self.frame(2,T+1000,position_snapshot=self.snapshot(2,T+1000,flat=True)),T+1000)
        self.assertTrue(r['fixture_flat_evidence']);self.assertFalse(r['execution_authority'])
    def test_insufficient_margin_latches_even_if_later_budget_recovers(self):
        self.cancel_zero();self.assertTrue(self.g.evaluate(self.frame(equity='0',other_reserves='1'),T)['halted'])
        self.assertTrue(self.g.evaluate(self.frame(2,T+1000),T+1000)['halted'])
    def test_partial_fill_reservation_and_unknown_cancel_remain_blocked(self):
        self.c.request();self.c.observe(event(1,'PARTIAL','.01'))
        self.i.apply(Fill('D1','P1','TESTCFD',OWNER,1,'.01','100.03','.005',T))
        self.assertTrue(self.g.evaluate(self.frame(),T)['halted'])
    def test_source_change_during_read_is_detected_by_second_fence(self):
        self.cancel_zero();f=self.frame();original=self.i.view
        def changed(*a,**kw):
            result=original(*a,**kw)
            with self.i.store.db:self.i.store.event('SYNTHETIC_CONCURRENT_CHANGE',{})
            return result
        with patch.object(self.i,'view',side_effect=changed):
            with self.assertRaises(Blocked):self.g.evaluate(f,T)
        self.assertTrue(self.g.store.get('state')['uncertain'])
    def test_crash_after_watchdog_effect_never_blindly_retries(self):
        self.cancel_zero();f=self.frame();original=self.g.store.event
        def fail(kind,details):
            if kind=='UNIFIED_EVIDENCE_COMPLETE':raise RuntimeError('SYNTHETIC_COMMIT_INTERRUPTION')
            return original(kind,details)
        with patch.object(self.g.store,'event',side_effect=fail):
            with self.assertRaises(RuntimeError):self.g.evaluate(f,T)
        self.g.close();self.g=SafetyFacade(self.root/'g',self.scope,self.c,self.i,self.r,self.w)
        chain=self.w.store.verify()
        with self.assertRaises(Blocked):self.g.evaluate(f,T)
        self.assertEqual(self.w.store.verify(),chain)
    def test_conflicting_replay_or_gap_cannot_replace_evidence(self):
        self.cancel_zero();self.g.evaluate(self.frame(),T)
        for f in (self.frame(1,equity='999'),self.frame(3,T+1000)):
            with self.subTest(f=f),self.assertRaises(Blocked):self.g.evaluate(f,T+1000)
    def test_foreign_or_unbounded_mode_cannot_create_gate(self):
        for scope in (replace(self.scope,mode='DEMO'),replace(self.scope,expires_ms=T+300001)):
            with self.subTest(scope=scope),self.assertRaises(Blocked):SafetyFacade(self.root/'forbidden',scope,self.c,self.i,self.r,self.w,initialize=True)

class FaultMatrixTests(unittest.TestCase):
    def test_watchdog_clock_cannot_regress_after_fresh_replay(self):
        from execution_lab.watchdog import Health
        with tempfile.TemporaryDirectory() as d:
            w=Watchdog(Path(d)/'w',initialize=True)
            try:
                h=Health(1,T,T,T,T,T+60000);w.sample(h,T);w.sample(h,T+4000)
                with self.assertRaises(Blocked):w.sample(Health(2,T+1000,T+1000,T+1000,T+1000,T+60000),T+1500)
            finally:w.close()
    def test_conservative_fx_rounding_boundaries(self):
        fx=(FX('EUR','USD','1.10','1.12',T),)
        for q in ('0.01','1','0.0001'):
            for amount in ('0.001','1','12.345','1000'):
                a=Decimal(amount)
                self.assertLessEqual(convert(amount,'EUR','USD',fx,T,quantum=q),a*Decimal('1.10'))
                self.assertLessEqual(convert(str(-a),'EUR','USD',fx,T,quantum=q),-a*Decimal('1.12'))
                self.assertGreaterEqual(convert(amount,'EUR','USD',fx,T,reserve=True,quantum=q),a*Decimal('1.12'))
    def test_fx_stale_future_matrix(self):
        for delta in (-5001,1,60000):
            with self.subTest(delta=delta),self.assertRaises(Blocked):convert('1','EUR','USD',(FX('EUR','USD','1','1',T+delta),),T)
    def test_freshness_boundaries_fail_closed(self):
        for age in (5001,60000):
            x=FacadeTests();x.setUp()
            try:
                x.cancel_zero()
                with self.assertRaises(Blocked):x.g.evaluate(x.frame(),T+age)
            finally:x.tearDown()
    def test_complete_flag_disconnect_and_negative_margin_inputs(self):
        for changes in ({'snapshot_complete':False},{'connected':False},{'equity':'-1'}):
            x=FacadeTests();x.setUp()
            try:
                x.cancel_zero()
                if 'equity' in changes:
                    with self.assertRaises(ValueError):x.g.evaluate(x.frame(**changes),T)
                else:self.assertTrue(x.g.evaluate(x.frame(**changes),T)['halted'])
            finally:x.tearDown()

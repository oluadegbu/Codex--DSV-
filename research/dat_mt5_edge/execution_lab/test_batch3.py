from dataclasses import replace
from decimal import Decimal
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from phase7.simulator import Blocked
from operator_strategy.fill_replay import FillReplay
from operator_strategy.test_adapter_events import intent,event
from execution_lab.cancellation import CancelReview
from execution_lab.economics import FX,Spec,convert,margin,margin_budget,pnl
from execution_lab.inventory import Fill,Inventory
from execution_lab.watchdog import Health,Watchdog
from execution_lab.native_prep import source_manifest,review_build_record,SOURCE_SHA256

T=1735776000000
OWNER='a'*64
OTHER='b'*64

class Cancellation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)
        self.r=FillReplay(self.path/'replay',intent(),initialize=True,owner_digest=OWNER)
        self.c=CancelReview(self.path/'cancel',self.r,initialize=True)
    def tearDown(self):self.c.close();self.r.close();self.tmp.cleanup()
    def test_cancel_request_does_not_claim_ack_or_dispatch(self):
        v=self.c.request();self.assertTrue(v['unresolved']);self.assertFalse(v['cancel_confirmed']);self.assertFalse(v['execution_authority'])
    def test_partial_fill_while_cancel_pending_keeps_exposure_visible(self):
        self.c.request();v=self.c.observe(event(1,'PARTIAL','.01'))
        self.assertEqual(v['observed_fill_lots'],'0.01');self.assertTrue(v['unresolved'])
    def test_cancel_ack_keeps_partial_exposure(self):
        self.c.request();self.c.observe(event(1,'PARTIAL','.01'));v=self.c.observe(event(2,'CANCELLED','.01'))
        self.assertTrue(v['cancel_confirmed']);self.assertEqual(v['observed_fill_lots'],'0.01')
    def test_late_fill_after_cancel_latches_and_survives_restart(self):
        self.c.request();self.c.observe(event(1,'CANCELLED','0'))
        with self.assertRaises(Blocked):self.c.observe(event(2,'FILLED','.03'))
        self.assertEqual(self.c.view()['observed_fill_lots'],'0.03')
        self.c.close();self.c=CancelReview(self.path/'cancel',self.r)
        self.assertTrue(self.c.view()['quarantined'])
        with self.assertRaises(Blocked):self.c.request()
    def test_full_fill_wins_cancel_race_without_blind_retry(self):
        self.c.request();v=self.c.observe(event(1,'FILLED','.03'))
        self.assertFalse(v['unresolved']);self.assertFalse(v['submission_retry_allowed']);self.assertFalse(v['cancel_confirmed'])
    def test_exact_event_replay_is_idempotent(self):
        e=event(1,'PARTIAL','.01');self.c.observe(e);chain=self.c.store.verify()
        self.c.observe(e);self.assertEqual(self.c.store.verify(),chain)
    def test_conflicting_duplicate_quarantined(self):
        self.c.observe(event(1,'PARTIAL','.01'))
        with self.assertRaises(Blocked):self.c.observe(event(1,'PARTIAL','.02'))
        self.assertTrue(self.c.view()['quarantined'])
    def test_gap_cannot_prove_cancel_completion(self):
        v=self.c.observe(event(2,'CANCELLED','0'));self.assertTrue(v['quarantined']);self.assertTrue(v['unresolved'])
    def test_crash_between_durable_intent_and_replay_never_retries(self):
        with self.c.store.db:
            s=self.c.store.get('state');s['pending']='f'*64;self.c.store.put('state',s)
        self.c.close();self.c=CancelReview(self.path/'cancel',self.r)
        self.assertTrue(self.c.view()['quarantined']);self.assertEqual(len(self.r.store.get('events')),0)
    def test_unknown_order_is_unresolved_without_cancel_request(self):
        self.assertTrue(self.c.view()['unresolved'])
    def test_crash_after_replay_keeps_fill_visible_and_requires_reconciliation(self):
        original=self.c.store.event
        def fail(kind,details):
            if kind=='CANCEL_OBSERVATION_RECONCILED':raise RuntimeError('synthetic crash after effect')
            return original(kind,details)
        with patch.object(self.c.store,'event',side_effect=fail):
            with self.assertRaises(RuntimeError):self.c.observe(event(1,'FILLED','.03'))
        self.c.close();self.c=CancelReview(self.path/'cancel',self.r)
        self.assertTrue(self.c.view()['quarantined']);self.assertEqual(self.c.view()['observed_fill_lots'],'0.03')
    def test_foreign_event_is_not_adopted(self):
        with self.assertRaises(Blocked):self.c.observe(event(1,'ACK','0',account='OTHER'))
        self.assertEqual(self.r.store.get('events'),[])

class Economics(unittest.TestCase):
    def setUp(self):self.fx=(FX('EUR','USD','1.10','1.12',T),)
    def test_positive_receipt_and_negative_liability_use_opposite_sides(self):
        self.assertEqual(convert('10','EUR','USD',self.fx,T),Decimal('11.00'))
        self.assertEqual(convert('-10','EUR','USD',self.fx,T),Decimal('-11.20'))
    def test_inverse_receipt_liability_and_margin_rounding(self):
        self.assertEqual(convert('11.2','USD','EUR',self.fx,T),Decimal('10.00'))
        self.assertEqual(convert('-11.2','USD','EUR',self.fx,T),Decimal('-10.19'))
        self.assertEqual(convert('10','EUR','USD',self.fx,T,reserve=True),Decimal('11.20'))
    def test_same_currency_and_negative_reserve(self):
        self.assertEqual(convert('-1.001','USD','USD',(),T),Decimal('-1.01'))
        with self.assertRaises(Blocked):convert('-1','USD','USD',(),T,reserve=True)
    def test_stale_crossed_unknown_or_ambiguous_fx_rejected(self):
        for quotes in ((),(replace(self.fx[0],asof_ms=T-5001),),(replace(self.fx[0],bid='1.2'),),self.fx+self.fx,(replace(self.fx[0],source='BROKER_UNVERIFIED'),)):
            with self.subTest(quotes=quotes),self.assertRaises(Blocked):convert('1','EUR','USD',quotes,T)
    def test_multihop_not_guessed(self):
        with self.assertRaises(Blocked):convert('1','GBP','USD',(FX('GBP','EUR','1','1',T),)+self.fx,T)
    def test_notional_and_fixed_margin_modes(self):
        self.assertEqual(margin(Spec(),'.01','100','USD',(),T),Decimal('10.00'))
        s=replace(Spec(),margin_mode='FIXED_PER_LOT')
        self.assertEqual(margin(s,'.01','100','USD',(),T),Decimal('.10'))
        self.assertEqual(margin(s,'.01','100','USD',(),T,maintenance=True),Decimal('.05'))
    def test_margin_currency_liability_conversion(self):
        s=replace(Spec(),pnl_currency='EUR',margin_currency='EUR')
        self.assertEqual(margin(s,'.01','100','USD',self.fx,T),Decimal('11.20'))
    def test_free_margin_reservations_and_stress_never_grant_authority(self):
        r=margin_budget('10','20','5','6');self.assertFalse(r['fixture_budget_sufficient']);self.assertFalse(r['execution_authority'])
        with self.assertRaises(Blocked):margin_budget('1','10','0','0',stress='.9')
    def test_pnl_costs_and_adverse_fx(self):
        s=replace(Spec(),pnl_currency='EUR',margin_currency='EUR')
        self.assertEqual(pnl(s,'.01',1,'100','101','USD',self.fx,T,commission='.1'),Decimal('.99'))
        self.assertEqual(pnl(s,'.01',1,'100','99','USD',self.fx,T,commission='.1'),Decimal('-1.24'))
    def test_unverified_modes_lots_and_nonfinite_rejected(self):
        for s in (replace(Spec(),synthetic=False),replace(Spec(),margin_mode='UNKNOWN'),replace(Spec(),leverage=True)):
            with self.subTest(s=s),self.assertRaises(Blocked):margin(s,'.01','100','USD',(),T)
        for q in ('.001','.11','NaN'):
            with self.subTest(q=q),self.assertRaises(ValueError):margin(Spec(),q,'100','USD',(),T)


def fill(name='D1',side=1,qty='.02',price='100',effect='FILL',pid='P1',owner=OWNER):
    return Fill(name,pid,'TESTCFD',owner,side,qty,price,'0',T,effect)

class InventoryTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name);self.i=Inventory(self.path/'book','NETTING',(OWNER,OTHER),initialize=True)
    def tearDown(self):self.i.close();self.tmp.cleanup()
    def test_net_same_direction_weighted_average(self):
        self.i.apply(fill());s=self.i.apply(fill('D2',qty='.02',price='102'))
        self.assertEqual(s['positions']['TESTCFD']['entry'],'101');self.assertEqual(s['positions']['TESTCFD']['lots'],'0.04')
    def test_partial_reduce_realizes_pnl_without_resetting_average(self):
        self.i.apply(fill());s=self.i.apply(fill('D2',side=-1,qty='.01',price='102'))
        self.assertEqual(s['realized_pnl'],'2.00');self.assertEqual(s['positions']['TESTCFD']['entry'],'100')
    def test_net_reversal_sets_new_cost_basis(self):
        self.i.apply(fill());s=self.i.apply(fill('D2',side=-1,qty='.03',price='101'))
        p=s['positions']['TESTCFD'];self.assertEqual((p['side'],p['lots'],p['entry']),(-1,'0.01','101'));self.assertEqual(s['realized_pnl'],'2.00')
    def test_flat_and_reopen_gets_new_ticket(self):
        self.i.apply(fill());self.i.apply(fill('D2',side=-1))
        self.assertTrue(self.i.view('100','100.02',(),T)['flat_inventory_in_fixture_model'])
        self.i.apply(fill('D3',pid='P2'));self.assertEqual(self.i.store.get('state')['positions']['TESTCFD']['position_id'],'P2')
    def test_mixed_owner_netting_quarantines_instead_of_adoption(self):
        self.i.apply(fill())
        with self.assertRaises(Blocked):self.i.apply(fill('D2',owner=OTHER))
        self.assertTrue(self.i.store.get('state')['halted'])
    def test_duplicate_and_restart_one_effect(self):
        f=fill();self.i.apply(f);chain=self.i.store.verify();self.i.apply(f);self.assertEqual(self.i.store.verify(),chain)
        self.i.close();self.i=Inventory(self.path/'book','NETTING',(OWNER,OTHER));self.assertEqual(len(self.i.store.get('state')['seen']),1)
    def test_hedged_tickets_do_not_offset_gross_margin_or_caps(self):
        self.i.close();self.i=Inventory(self.path/'hedge','HEDGING',(OWNER,OTHER),initialize=True)
        self.i.apply(fill(effect='OPEN'));self.i.apply(fill('D2',side=-1,effect='OPEN',pid='P2',owner=OTHER))
        r=self.i.view('100','100.02',(),T);self.assertIn('HARD_POSITION_CAP_EXCEEDED',r['issues']);self.assertGreater(Decimal(r['gross_margin_reserve']),0);self.assertFalse(r['execution_authority'])
    def test_hedged_close_cannot_reduce_another_owner(self):
        self.i.close();self.i=Inventory(self.path/'hedge','HEDGING',(OWNER,OTHER),initialize=True);self.i.apply(fill(effect='OPEN'))
        with self.assertRaises(Blocked):self.i.apply(fill('D2',side=-1,effect='CLOSE',owner=OTHER))
    def test_hedged_partial_close_and_commission(self):
        self.i.close();self.i=Inventory(self.path/'hedge','HEDGING',(OWNER,),initialize=True)
        self.i.apply(fill(effect='OPEN'));s=self.i.apply(replace(fill('D2',side=-1,qty='.01',price='101',effect='CLOSE'),commission='.01'))
        self.assertEqual(s['realized_pnl'],'0.99');self.assertEqual(s['positions']['P1']['lots'],'0.01')
    def test_malformed_fill_identity_latches_instead_of_leaving_healthy_flat_state(self):
        with self.assertRaises(Blocked):self.i.apply(replace(fill(),deal_id=[]))
        self.assertTrue(self.i.store.get('state')['halted'])
        self.assertFalse(self.i.view('100','100.02',(),T)['flat_inventory_in_fixture_model'])
    def test_observed_over_limit_inventory_remains_visible_but_blocked(self):
        self.i.apply(fill(qty='.10'));self.i.apply(fill('D2',qty='.10'))
        r=self.i.view('100','100.02',(),T);self.assertIn('HARD_LOT_CAP_EXCEEDED',r['issues']);self.assertIsNone(r['gross_margin_reserve'])


def healthy(seq=1,at=T,**kw):return replace(Health(seq,at,at,at,at,at+60000),**kw)

class WatchdogTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'watch';self.w=Watchdog(self.path,initialize=True)
    def tearDown(self):self.w.close();self.tmp.cleanup()
    def test_two_fresh_complete_zero_samples_required(self):
        self.assertFalse(self.w.sample(healthy(),T)['two_sample_flat_evidence_in_fixture_model'])
        r=self.w.sample(healthy(2,T+1000),T+1000);self.assertTrue(r['two_sample_flat_evidence_in_fixture_model']);self.assertFalse(r['broker_flat_verified'])
    def test_replay_cannot_become_second_zero_sample(self):
        h=healthy();self.w.sample(h,T);self.assertFalse(self.w.sample(h,T+1000)['two_sample_flat_evidence_in_fixture_model'])
    def test_expired_replay_latches_instead_of_renewing_health(self):
        h=healthy();self.w.sample(h,T);self.assertTrue(self.w.sample(h,T+5001)['halted'])
    def test_disconnect_latches_across_restart(self):
        self.w.sample(healthy(connected=False),T);self.w.close();self.w=Watchdog(self.path)
        self.assertTrue(self.w.sample(healthy(2,T+1000),T+1000)['halted'])
    def test_incomplete_or_pending_or_foreign_never_flat(self):
        for kw in ({'snapshot_complete':False},{'pending_ids':('ORDER',)},{'foreign_ids':('FOREIGN',)},{'position_ids':('P',)},{'cancel_uncertain':True}):
            with tempfile.TemporaryDirectory() as d:
                w=Watchdog(Path(d)/'w',initialize=True)
                try:
                    w.sample(healthy(**kw),T);self.assertFalse(w.sample(healthy(2,T+1000,**kw),T+1000)['two_sample_flat_evidence_in_fixture_model'])
                finally:w.close()
    def test_sequence_gap_or_identity_conflict_blocks(self):
        self.w.sample(healthy(),T);self.assertTrue(self.w.sample(healthy(3,T+1000),T+1000)['halted'])
        with self.assertRaises(Blocked):self.w.sample(healthy(4,T+2000,account='OTHER'),T+2000)
    def test_backwards_clock_is_not_recovery(self):
        self.w.sample(healthy(),T)
        with self.assertRaises(Blocked):self.w.sample(healthy(2,T-1),T-1)
    def test_snapshot_timestamp_cannot_regress_behind_fresh_sequence(self):
        self.w.sample(healthy(),T);self.w.sample(healthy(2,T+1000),T+1000)
        with self.assertRaises(Blocked):self.w.sample(healthy(3,T+500),T+1000)
    def test_scope_expiry_and_journal_failure(self):
        self.assertTrue(self.w.sample(healthy(approval_expires_ms=T,journal_ok=False),T)['halted'])
    def test_flat_evidence_does_not_reset_emergency_latch(self):
        self.w.sample(healthy(connected=False),T);self.w.sample(healthy(2,T+1000),T+1000)
        r=self.w.sample(healthy(3,T+2000),T+2000);self.assertTrue(r['two_sample_flat_evidence_in_fixture_model']);self.assertTrue(r['halted']);self.assertFalse(r['execution_authority'])
    def test_fresh_new_baseline_after_old_zero_window(self):
        self.w.sample(healthy(),T);self.w.sample(healthy(2,T+6000),T+6000)
        self.assertTrue(self.w.sample(healthy(3,T+7000),T+7000)['two_sample_flat_evidence_in_fixture_model'])

class NativePrep(unittest.TestCase):
    def setUp(self):self.source=(Path(__file__).resolve().parents[1]/'phase71/ReadOnlyDemoPreflight.mq5').read_text()
    def test_published_source_manifest_remains_disabled(self):
        m=source_manifest(self.source);self.assertEqual(m['source_sha256'],SOURCE_SHA256);self.assertFalse(m['operational_ready']);self.assertFalse(m['native_compilation_verified'])
    def test_source_mutation_and_whitespace_change_reject(self):
        for s in (self.source+'\n',self.source+'\nvoid Evil(){OrderSend();}'):
            with self.subTest(suffix=s[-20:]),self.assertRaises(ValueError):source_manifest(s)
    def record(self,b):return dict(source_sha256=SOURCE_SHA256,ex5_sha256=hashlib.sha256(b).hexdigest(),compiler_sha256='a'*64,compiler_version='SYNTHETIC_FIXTURE_NOT_REAL_BUILD',compile_log_sha256='b'*64,independent_review_reference='SYNTHETIC_REFERENCE_ONLY')
    def test_supplied_binary_record_consistency_never_proves_native_compilation(self):
        b=b'NOT_AN_EX5_SYNTHETIC_BYTES';r=review_build_record(self.source,b,self.record(b))
        self.assertTrue(r['offline_build_record_consistent']);self.assertFalse(r['source_to_binary_provenance_independently_verified']);self.assertFalse(r['gate_a_authorized'])
    def test_hash_mismatch_or_missing_review_rejected(self):
        b=b'FIXTURE';r=self.record(b);r['ex5_sha256']='0'*64
        with self.assertRaises(Blocked):review_build_record(self.source,b,r)
        r=self.record(b);r['independent_review_reference']=''
        with self.assertRaises(Blocked):review_build_record(self.source,b,r)

class CrossModelTests(unittest.TestCase):
    def test_cancel_uncertainty_blocks_watchdog_flat_and_no_resume_after_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=FillReplay(root/'r',intent(),initialize=True,owner_digest=OWNER)
            c=CancelReview(root/'c',r,initialize=True);i=Inventory(root/'i','NETTING',(OWNER,),initialize=True);w=Watchdog(root/'w',initialize=True)
            try:
                c.request();c.observe(event(1,'PARTIAL','.01'));i.apply(fill(qty='.01'))
                state=c.view();v=w.sample(healthy(cancel_uncertain=state['unresolved'],position_ids=('P1',),pending_ids=('ORDER',)),T)
                self.assertTrue(v['halted']);self.assertFalse(v['two_sample_flat_evidence_in_fixture_model'])
                c.observe(event(2,'CANCELLED','.01'));i.apply(fill('CLOSE',side=-1,qty='.01'))
                self.assertTrue(i.view('100','100.02',(),T)['flat_inventory_in_fixture_model'])
                w.sample(healthy(2,T+1000),T+1000);v=w.sample(healthy(3,T+2000),T+2000)
                self.assertTrue(v['two_sample_flat_evidence_in_fixture_model']);self.assertTrue(v['halted']);self.assertFalse(v['execution_authority'])
            finally:w.close();i.close();c.close();r.close()
    def test_currency_inventory_uses_conservative_loss_conversion(self):
        with tempfile.TemporaryDirectory() as d:
            i=Inventory(Path(d)/'i','NETTING',(OWNER,),spec=replace(Spec(),pnl_currency='EUR',margin_currency='EUR'),initialize=True)
            try:
                i.apply(fill());v=i.view('99','99.02',(FX('EUR','USD','1.10','1.12',T),),T)
                self.assertEqual(Decimal(v['unrealized_usd']),Decimal('-2.24'))
                self.assertEqual(Decimal(v['gross_margin_reserve']),Decimal('22.19'))
            finally:i.close()
    def test_no_network_or_process_in_offline_models(self):
        with patch('socket.socket',side_effect=AssertionError('network forbidden')),patch('subprocess.Popen',side_effect=AssertionError('process forbidden')):
            self.assertFalse(margin_budget('10','100','0','0')['execution_authority'])
            self.assertEqual(convert('1','USD','USD',(),T),Decimal('1.00'))

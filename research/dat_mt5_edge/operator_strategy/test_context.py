from dataclasses import replace
from decimal import Decimal
from datetime import datetime,timezone
import json
import unittest
from phase7.simulator import Blocked,canonical
from operator_strategy.context import FixturePolicy,market_fixture,decode_context,reduction,enter_with_context,session_fixture
import operator_strategy.test_runtime as prior
from operator_strategy.test_runtime import config,strategy,bars
from phase7.test_simulator import T

P=FixturePolicy('FIXTURE_CONTEXT','TESTCFD','SYNTHETIC_CONTEXT_LINEAGE')


class ContextTests(unittest.TestCase):
    setUp=prior.OperatorTests.setUp;tearDown=prior.OperatorTests.tearDown;runtime=prior.OperatorTests.runtime
    def raw(self):return market_fixture(P,bars()[60],T,'100','100.02',used_risk='0.1',risk_cap='1')

    def test_computed_units_and_unknown_confidence(self):
        o=decode_context(self.raw(),P,T)
        self.assertEqual(Decimal(o['spread'].value),Decimal('.02'));self.assertEqual(o['risk_utilization'].value,'0.1')
        self.assertNotIn('signal_confidence',o)

    def test_unit_source_symbol_quality_and_provenance_rejected(self):
        for key,val in [('source_id','OTHER'),('symbol','EURUSD'),('provenance_ref','UNREGISTERED'),('quality','UNVERIFIED')]:
            c=json.loads(self.raw());c[key]=val
            with self.subTest(key=key),self.assertRaises(Blocked):decode_context(canonical(c).encode(),P,T)
        c=json.loads(self.raw());c['metrics']['spread']['unit']='PIPS'
        with self.assertRaises(Blocked):decode_context(canonical(c).encode(),P,T)

    def test_stale_future_and_nonfinite_metrics_rejected(self):
        for key,val in [('asof_ms',T-5001),('asof_ms',T+1),('value','NaN')]:
            c=json.loads(self.raw());c['metrics']['spread'][key]=val
            with self.subTest(val=val),self.assertRaises(ValueError):decode_context(canonical(c).encode(),P,T)

    def test_uncalibrated_confidence_rejected_even_with_plausible_score(self):
        c=json.loads(self.raw());c['metrics']['signal_confidence']={'value':'0.9','unit':'PROBABILITY','asof_ms':T,'calibration_ref':'MADE_UP'}
        with self.assertRaises(Blocked):decode_context(canonical(c).encode(),P,T)

    def test_approved_reduction_flows_through_existing_controller(self):
        r=self.runtime();thresholds=({'metric':'spread','above':'.01','multiplier':'.5'},)
        self.assertEqual(enter_with_context(r,T,bars(),self.raw(),P,thresholds)['status'],'OPEN')
        self.assertEqual(self.e.policy.risk_per_trade,'1.00')

    def test_no_risk_increase_and_no_rounding_up_below_floor(self):
        o=decode_context(self.raw(),P,T)
        for factor in ('1.1','0.1'):
            with self.subTest(factor=factor),self.assertRaises(Blocked):reduction(strategy(),o,({'metric':'spread','above':'0','multiplier':factor},))

    def test_mode_a_remains_advisory_with_missing_optional_context(self):
        c=config();c['intelligence']['mode']='A'
        self.assertEqual(reduction(strategy(c),{},({'metric':'volatility','above':'0','multiplier':'.5'},)),'1')

    def test_mode_b_required_context_cannot_be_fabricated(self):
        c=config();c['intelligence']['required_metrics']=['signal_confidence']
        with self.assertRaises(Blocked):enter_with_context(self.runtime(c),T,bars(),self.raw(),P)

    def test_session_DST_is_explicit_not_fixed_EST(self):
        for stamp,offset in [('2025-01-15T14:00:00+00:00',-18000),('2025-07-15T13:00:00+00:00',-14400)]:
            now=int(datetime.fromisoformat(stamp).timestamp()*1000);s=session_fixture(now,'America/New_York')
            self.assertEqual(s['minute'],540);self.assertEqual(s['utc_offset_seconds'],offset)

    def test_crossed_quote_and_invalid_risk_units_rejected(self):
        with self.assertRaises(Blocked):market_fixture(P,bars()[60],T,'101','100')
        with self.assertRaises(ValueError):market_fixture(P,bars()[60],T,'100','100.02',used_risk='-1')

    def test_mode_c_uses_same_context_trust_and_reduction_boundaries(self):
        c=config();c['intelligence']['mode']='C'
        self.assertEqual(enter_with_context(self.runtime(c),T,bars(),self.raw(),P,({'metric':'spread','above':'.01','multiplier':'.5'},))['status'],'OPEN')

    def test_context_spread_cannot_disagree_with_executable_quote(self):
        raw=market_fixture(P,bars()[60],T,'100','100.03')
        with self.assertRaises(Blocked):enter_with_context(self.runtime(),T,bars(),raw,P)
        self.assertEqual(self.b.orders(),{})

    def test_reduced_minimum_size_still_blocked_by_hard_sizing(self):
        c=config();c['risk']['max_risk']='.2'
        with self.assertRaises(Blocked):enter_with_context(self.runtime(c),T,bars(),self.raw(),P,({'metric':'spread','above':'0','multiplier':'.25'},))
        self.assertEqual(self.b.orders(),{})

"""Synthetic acceptance/regression tests, not market data or profitability evidence."""
from dataclasses import replace
from decimal import Decimal
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from operator_strategy.runtime import (load_strategy, OperatorRuntime, Bar, Observation,
                                       assess, select_strategy, value, LABELS)
from phase7.simulator import Controller, SimBroker, Policy, Identity, Blocked, canonical
from phase7.test_simulator import T, raw_quote
from phase6_2.readiness import research_gate, Fold


def config():
    c=json.loads(Path(__file__).with_name('example.json').read_text());c['enabled']=True
    return c


def strategy(c=None): return load_strategy(canonical(c or config()).encode())


def bars(now=T, closes=('99','100','101'), frame=60):
    end=now//(frame*1000)*(frame*1000)
    return {frame:tuple(Bar(end-(len(closes)-1-i)*frame*1000,p) for i,p in enumerate(closes))}


class OperatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.b=SimBroker(self.root/'b',initialize=True)
        self.e=Controller(self.root/'c',self.b,initialize=True)
        self.e.on_quote(raw_quote(),T);self.e.recover(T)

    def tearDown(self):
        self.e.close();self.b.close();self.tmp.cleanup()

    def runtime(self,c=None,**kw):
        s=strategy(c);return OperatorRuntime(self.e,s,s.digest,**kw)

    def test_unvalidated_load_and_execution_without_certification(self):
        r=self.runtime();result=r.enter(T,bars(),{})
        self.assertEqual(result['status'],'OPEN')
        self.assertEqual(result['request']['quantity'],'0.01')
        self.assertEqual(r.strategy.config['research_status'],'OPERATOR_DEFINED_UNVALIDATED')

    def test_all_research_labels_are_advisory_not_execution_authority(self):
        for label in LABELS:
            c=config();c['research_status']=label
            s=strategy(c)
            self.assertFalse(assess(s,{},T)['execution_authority'])
            with self.assertRaises(Blocked): OperatorRuntime(self.e,s,s.digest,mode='DEMO')

    def test_exact_definition_operator_approval_required(self):
        s=strategy()
        with self.assertRaises(Blocked): OperatorRuntime(self.e,s,'0'*64)
        with self.assertRaises(Blocked): OperatorRuntime(self.e,replace(s,definition=s.definition+' '),s.digest)

    def test_invalid_configs(self):
        bad=[]
        for key,val in [('version',True),('enabled',1),('research_status','PROVEN_PROFITABLE'),('instruments',['TESTCFD','TESTCFD'])]:
            c=config();c[key]=val;bad.append(c)
        for path,val in [('stop_ticks',0),('target_ticks',-1),('max_risk','NaN'),('signal_life_ms',30001)]:
            c=config();c['risk'][path]=val;bad.append(c)
        c=config();c['management']['trailing_trigger_ticks']=3;bad.append(c)
        c=config();c['entries'][0]['all'][0]['op']='eval';bad.append(c)
        c=config();c['intelligence']['approved_min_multiplier']='1.1';bad.append(c)
        c=config();c['intelligence']['mode']='D';bad.append(c)
        c=config();c['entries'][0]['all'][0]['left']['timeframe']=True;bad.append(c)
        for c in bad:
            with self.subTest(c=c),self.assertRaises(ValueError): strategy(c)
        self.assertEqual(self.b.orders(),{})

    def test_unknown_fields_and_duplicate_json_rejected(self):
        c=config();c['order_send']=True
        with self.assertRaises(ValueError): strategy(c)
        with self.assertRaises(ValueError): load_strategy(b'{"id":1,"id":2}')
        with self.assertRaises(ValueError): load_strategy(b'x'*32769)

    def test_config_immutable_and_version_changes_identity(self):
        s=strategy();c=s.config;c['risk']['max_risk']='999'
        self.assertEqual(s.config['risk']['max_risk'],'1.00')
        c=config();c['version']=2
        self.assertNotEqual(s.digest,strategy(c).digest)

    def test_disabled_entry_rejected(self):
        c=config();c['enabled']=False
        with self.assertRaises(Blocked): self.runtime(c).enter(T,bars(),{})

    def test_session_and_instrument_restrictions(self):
        c=config();c['instruments']=['EURUSD']
        with self.assertRaises(Blocked): self.runtime(c).enter(T,bars(),{})
        c=config();c['session']['weekdays']=[6]
        with self.assertRaises(Blocked): self.runtime(c).enter(T,bars(),{})
        c=config();c['session'].update(start_minute=100,end_minute=101)
        with self.assertRaises(Blocked): self.runtime(c).enter(T,bars(),{})

    def test_long_and_short_rules(self):
        c=config();c['entries'][0]['side']=-1;c['entries'][0]['all'][0]['op']='LT'
        self.assertEqual(self.runtime(c).enter(T,bars(closes=('101','100','99')),{})['status'],'OPEN')

    def test_multi_timeframe_closed_context(self):
        c=config();rule=copy.deepcopy(c['entries'][0]['all'][0]);rule['left']['timeframe']=3600;rule['right']['timeframe']=3600
        c['entries'][0]['all'].append(rule)
        history={**bars(),**bars(frame=3600)}
        self.assertEqual(self.runtime(c).enter(T,history,{})['status'],'OPEN')

    def test_no_signal_or_conflicting_directions_blocks(self):
        with self.assertRaises(Blocked): self.runtime().enter(T,bars(closes=('101','100','99')),{})
        c=config();other=copy.deepcopy(c['entries'][0]);other['side']=-1;c['entries'].append(other)
        with self.assertRaises(Blocked): self.runtime(c).enter(T,bars(),{})

    def test_future_gap_stale_and_insufficient_context(self):
        invalid=[{60:(Bar(T+60000,'101'),)},bars(now=T-60000),{60:(Bar(T-180000,'99'),Bar(T-60000,'100'),Bar(T,'101'))},bars(closes=('100',))]
        for h in invalid:
            with self.subTest(h=h),self.assertRaises(Blocked):self.runtime().enter(T,h,{})

    def test_sma_ema_deterministic(self):
        history=bars(closes=('1','2','3','4','5'))
        self.assertEqual(value({'field':'sma','period':3,'timeframe':60},history,T),Decimal(4))
        self.assertEqual(value({'field':'ema','period':3,'timeframe':60},history,T),Decimal(4))

    def test_risk_cap_reduction_and_hard_ceiling(self):
        c=config();c['risk']['max_risk']='0.20'
        with self.assertRaises(Blocked):self.runtime(c).enter(T,bars(),{},requested_multiplier='0.25')
        self.assertEqual(self.b.orders(),{})
        self.assertEqual(self.runtime(c).enter(T,bars(),{},requested_multiplier='1')['status'],'OPEN')
        self.assertEqual(self.e.policy,Policy())

    def test_operator_risk_cannot_raise_hard_limit(self):
        c=config();c['risk'].update(max_risk='100000',stop_ticks=1000)
        with self.assertRaises(Blocked): self.runtime(c).enter(T,bars(),{})
        self.assertEqual(self.b.orders(),{})

    def test_adjustments_outside_approved_bounds_rejected(self):
        for x in ('0','0.1','1.1','NaN',True):
            with self.subTest(x=x),self.assertRaises(ValueError):self.runtime().enter(T,bars(),{},requested_multiplier=x)

    def test_mode_a_context_advisory_only(self):
        c=config();c['intelligence'].update(mode='A',required_metrics=['regime'],filters=[{'metric':'regime','min':'1','max':'1'}])
        s=strategy(c);self.assertIsNone(assess(s,{},T)['confidence'])
        with self.assertRaises(Blocked):assess(s,{},T,'0.5')
        self.assertEqual(self.runtime(c).enter(T,bars(),{})['status'],'OPEN')

    def test_mode_b_missing_context_fails_closed(self):
        c=config();c['intelligence']['required_metrics']=['event_risk']
        with self.assertRaises(Blocked):self.runtime(c).enter(T,bars(),{})
        obs={'event_risk':Observation('0',T,'SYNTHETIC_EVENT_FIXTURE')}
        self.assertEqual(self.runtime(c).enter(T,bars(),obs)['status'],'OPEN')

    def test_mode_b_filters_and_stale_evidence(self):
        c=config();c['intelligence']['filters']=[{'metric':'volatility','min':'1','max':'3'}]
        for obs in ({},{'volatility':Observation('4',T,'FIXTURE')},{'volatility':Observation('2',T-5001,'FIXTURE')},{'volatility':Observation('2',T+1,'FIXTURE')},{'volatility':Observation('2',T,'')}):
            with self.subTest(obs=obs),self.assertRaises(Blocked):self.runtime(c).enter(T,bars(),obs)
        self.assertEqual(self.runtime(c).enter(T,bars(),{'volatility':Observation('2',T,'FIXTURE')})['status'],'OPEN')

    def test_no_invented_confidence(self):
        s=strategy();a=assess(s,{},T)
        self.assertIsNone(a['confidence']);self.assertIn('signal_confidence',a['unknown_metrics'])
        self.assertEqual(assess(s,{'signal_confidence':Observation('0.4',T,'FIXTURE')},T)['confidence'],'0.4')

    def test_mode_c_only_approved_versioned_universe(self):
        c=config();c['intelligence']['mode']='C';one=strategy(c);c['version']=2;two=strategy(c)
        rec={one.digest:{'score':'1','evidence':'FIXTURE_CONTEXT'},two.digest:{'score':'2','evidence':'FIXTURE_CONTEXT'}}
        with self.assertRaises(Blocked):select_strategy((one,two),[one.digest],rec)
        chosen=select_strategy((one,two),[one.digest,two.digest],rec)
        self.assertEqual(chosen,two)
        self.assertEqual(OperatorRuntime(self.e,chosen,chosen.digest).enter(T,bars(),{})['status'],'OPEN')
        with self.assertRaises(Blocked):select_strategy((one,),[one.digest],{})

    def test_demo_live_and_unknown_modes_rejected(self):
        for mode in ('DEMO','LIVE','SHADOW','UNKNOWN'):
            with self.subTest(mode=mode),self.assertRaises(Blocked):self.runtime(mode=mode)
        with self.assertRaises(Blocked):Policy(identity=Identity(kind='REAL')).validate()

    def test_existing_position_cap_still_blocks(self):
        self.runtime().enter(T,bars(),{})
        c=config();c['version']=2
        with self.assertRaises(Blocked): self.runtime(c).enter(T,bars(),{})
        self.assertEqual(len(self.b.orders()),1)

    def test_duplicate_durable_suppression(self):
        r=self.runtime();one=r.enter(T,bars(),{});two=r.enter(T,bars(),{})
        self.assertEqual(one,two);self.assertEqual(len(self.b.orders()),1)
        self.e.close();self.b.close();self.b=SimBroker(self.root/'b');self.e=Controller(self.root/'c',self.b);self.e.recover(T)
        self.assertEqual(self.runtime().enter(T,bars(),{}),one)

    def test_cap_change_duplicate_conflict_halts(self):
        r=self.runtime();r.enter(T,bars(),{})
        with self.assertRaises(Blocked):r.enter(T,bars(),{},requested_multiplier='0.5')
        self.assertTrue(self.e.store.get('halted'))

    def test_emergency_stale_and_disconnected_controls_still_block(self):
        self.e.emergency_stop('TEST',T)
        with self.assertRaises(Blocked):self.runtime().enter(T,bars(),{})
        self.assertEqual(self.b.orders(),{})

    def test_stale_quote_and_account_mismatch(self):
        with self.assertRaises(Blocked):self.runtime().enter(T+5001,bars(),{})
        self.b.identity=Identity(account='FIXTURE-OTHER')
        with self.assertRaises(Blocked):self.runtime().enter(T,bars(),{})

    def test_rule_exit_owned_position_and_idempotent_close(self):
        runtime=self.runtime();runtime.enter(T,bars(),{});cid=next(iter(self.b.orders()))
        result=runtime.manage(cid,T,bars(closes=('101','100','99')))
        self.assertEqual(result['status'],'CLOSED');self.assertEqual(self.b.orders()[cid]['reason'],'OPERATOR_RULE_EXIT')
        self.assertEqual(self.e.close_owned(cid,T)['status'],'CLOSED')

    def test_wrong_strategy_cannot_manage_position(self):
        self.runtime().enter(T,bars(),{});cid=next(iter(self.b.orders()));c=config();c['version']=2
        with self.assertRaises(Blocked):self.runtime(c).manage(cid,T,bars())
        with self.assertRaises(Blocked):self.e.close_owned('UNOWNED',T)

    def test_break_even_and_trailing_tighten_only(self):
        c=config();c['management'].update(break_even_trigger_ticks=5,trailing_trigger_ticks=8,trailing_distance_ticks=4)
        r=self.runtime(c);r.enter(T,bars(),{});cid=next(iter(self.b.orders()))
        self.e.on_quote(raw_quote(2,T+1000,'100.15','100.17'),T+1000)
        self.assertEqual(r.manage(cid,T+1000,bars()),'TIGHTENED')
        self.assertEqual(self.b.orders()[cid]['request']['stop'],'100.11')
        self.e.on_quote(raw_quote(3,T+2000,'100.14','100.16'),T+2000)
        self.assertEqual(r.manage(cid,T+2000,bars()),'UNCHANGED')
        self.assertEqual(self.b.orders()[cid]['request']['stop'],'100.11')

    def test_peak_drawdown_blocks_independently_of_daily_limit_and_survives_restart(self):
        self.e.close()
        p=Policy(daily_loss='100',max_drawdown='0.05')
        self.e=Controller(self.root/'dd',self.b,p,initialize=True)
        self.e.on_quote(raw_quote(),T);self.e.recover(T)
        self.runtime().enter(T,bars(),{})
        self.e.on_quote(raw_quote(2,T+1000,'99.98','100.00'),T+1000)
        self.assertTrue(self.e.store.get('stopped'))
        self.assertTrue(all(x['status']=='CLOSED' for x in self.b.orders().values()))
        self.e.close();self.e=Controller(self.root/'dd',self.b,p);self.e.recover(T+1000)
        with self.assertRaises(Blocked):self.runtime().enter(T+1000,bars(),{})
        self.assertEqual(self.e.store.get('peak_equity'),'1000')

    def test_invalid_drawdown_policy_rejected(self):
        for x in ('0','NaN','-1'):
            with self.subTest(x=x),self.assertRaises(ValueError):Policy(max_drawdown=x).validate()

    def test_disconnected_order_is_not_granted_by_strategy(self):
        self.b.available=False
        with self.assertRaises(Blocked):self.runtime().enter(T,bars(),{})
        self.b.available=True
        self.assertEqual(self.b.orders(),{})

    def test_close_unknown_ack_reconciles_without_second_effect(self):
        self.runtime().enter(T,bars(),{});cid=next(iter(self.b.orders()))
        actual=self.b.reduce
        def lost(client_id,reason):
            actual(client_id,reason)
            from phase7.simulator import UnknownAcknowledgement
            raise UnknownAcknowledgement('SYNTHETIC_CLOSE_ACK_LOST')
        with patch.object(self.b,'reduce',side_effect=lost):
            with self.assertRaises(Blocked):self.e.close_owned(cid,T)
        cash=self.b.cash();self.e.recover(T)
        self.assertEqual(self.e.close_owned(cid,T)['status'],'CLOSED')
        self.assertEqual(self.b.cash(),cash)

    def test_disabled_entry_switch_persists_and_owned_close_survives(self):
        runtime=self.runtime();runtime.enter(T,bars(),{});cid=next(iter(self.b.orders()))
        runtime.set_enabled(False)
        with self.assertRaises(Blocked):runtime.enter(T,bars(),{})
        self.e.close();self.e=Controller(self.root/'c',self.b);self.e.recover(T)
        runtime=self.runtime()
        with self.assertRaises(Blocked):runtime.enter(T,bars(),{})
        self.assertEqual(runtime.manage(cid,T,bars(closes=('101','100','99')))['status'],'CLOSED')

    def test_invalid_confidence_not_invented_or_accepted(self):
        with self.assertRaises(Blocked):assess(strategy(),{'signal_confidence':Observation('3',T,'FIXTURE')},T)

    def test_no_network_process_or_plugin_execution(self):
        with patch('socket.socket',side_effect=AssertionError('network forbidden')),patch('subprocess.Popen',side_effect=AssertionError('process forbidden')):
            self.runtime().enter(T,bars(),{})

    def test_research_gate_remains_independent(self):
        self.runtime().enter(T,bars(),{})
        f=Fold('EMPTY',0,1,2,3)
        result=research_gate(folds=(f,),expected_by_fold={'EMPTY':{2}},observed_by_fold={'EMPTY':{2}},trades_by_fold={'EMPTY':[]})
        self.assertFalse(result['edge_certified']);self.assertFalse(result['execution_authority'])
        self.assertIn('CERTIFIED_DATA_EVIDENCE_REQUIRED',result['failures'])


if __name__=='__main__':unittest.main()

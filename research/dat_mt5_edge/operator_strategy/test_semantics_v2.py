from dataclasses import replace
import copy
import unittest
from phase7.simulator import Blocked
from operator_strategy.runtime import value,load_strategy,OperatorRuntime,canonical,Bar
import operator_strategy.test_runtime as prior
from operator_strategy.test_runtime import config,strategy,bars
from phase7.test_simulator import T,raw_quote


def v2():
    c=config();c['schema']='DAT_OPERATOR_STRATEGY_V2';c['version']=2
    for rule in [r for e in c['entries'] for r in e['all']]+c['exits']:
        for leg in ('left','right'):rule[leg]['warmup_bars']=rule[leg]['period']
    return c


class Semantics(unittest.TestCase):
    setUp=prior.OperatorTests.setUp;tearDown=prior.OperatorTests.tearDown;runtime=prior.OperatorTests.runtime

    def test_fixed_ema_ignores_older_history_prefix(self):
        o={'timeframe':60,'field':'ema','period':3,'warmup_bars':5}
        a=bars(closes=('1','2','3','4','5'))
        b=bars(closes=('999','333','1','2','3','4','5'))
        self.assertEqual(value(o,a,T),value(o,b,T))

    def test_insufficient_explicit_warmup_rejected(self):
        o={'timeframe':60,'field':'ema','period':3,'warmup_bars':5}
        with self.assertRaises(Blocked):value(o,bars(closes=('1','2','3','4')),T)

    def test_legacy_ema_new_entries_fail_with_no_orders(self):
        c=config();c['entries'][0]['all'][0]['right']['field']='ema'
        with self.assertRaises(Blocked):self.runtime(c).enter(T,bars(),{})
        self.assertEqual(self.b.orders(),{})

    def test_v2_ema_entry_uses_explicit_fixed_history(self):
        c=v2();o=c['entries'][0]['all'][0]['right'];o.update(field='ema',warmup_bars=5)
        self.assertEqual(self.runtime(c).enter(T,bars(closes=('97','98','99','100','101')),{})['status'],'OPEN')

    def test_v2_invalid_or_missing_warmup_rejected(self):
        for n in (0,2,1001,True):
            c=v2();c['entries'][0]['all'][0]['right']['warmup_bars']=n
            with self.subTest(n=n),self.assertRaises(Blocked):strategy(c)
        c=v2();del c['entries'][0]['all'][0]['left']['warmup_bars']
        with self.assertRaises(Blocked):strategy(c)

    def test_same_id_version_definition_reuse_blocked_even_if_new_digest_supplied(self):
        self.runtime();c=config();c['risk']['stop_ticks']=11
        with self.assertRaises(Blocked):self.runtime(c)

    def test_version_binding_survives_restart(self):
        self.runtime();self.e.close()
        from phase7.simulator import Controller
        self.e=Controller(self.root/'c',self.b);self.e.recover(T)
        self.runtime()
        import json
        records=[json.loads(row[0]) for row in self.e.store.db.execute('SELECT payload FROM events')]
        self.assertEqual(sum(r['kind']=='OPERATOR_DEFINITION_REGISTERED' for r in records),1)
        c=config();c['risk']['stop_ticks']=11
        with self.assertRaises(Blocked):self.runtime(c)

    def test_original_version_can_manage_after_replacement_and_disable(self):
        old=self.runtime();old.enter(T,bars(),{});cid=next(iter(self.b.orders()))
        old.set_enabled(False);new=self.runtime(v2())
        with self.assertRaises(Blocked):new.manage(cid,T,bars())
        self.assertEqual(old.manage(cid,T,bars(closes=('101','100','99')))['status'],'CLOSED')

    def test_corrupted_owner_map_cannot_adopt_position(self):
        r=self.runtime();r.enter(T,bars(),{});cid=next(iter(self.b.orders()))
        with self.e.store.db:self.e.store.put('operator_owners',{})
        with self.assertRaises(Blocked):r.manage(cid,T,bars())

    def test_opposing_false_rule_cannot_hide_missing_context(self):
        c=config();other=copy.deepcopy(c['entries'][0]);other['side']=-1
        other['all'][0]['op']='LT';second=copy.deepcopy(other['all'][0])
        second['left']['timeframe']=3600;second['right']['timeframe']=3600
        other['all'].append(second);c['entries'].append(other)
        with self.assertRaises(Blocked):self.runtime(c).enter(T,bars(),{})
        self.assertEqual(self.b.orders(),{})

    def test_new_unvalidated_version_still_executes(self):
        self.runtime();c=v2()
        self.assertEqual(self.runtime(c).enter(T,bars(),{})['status'],'OPEN')

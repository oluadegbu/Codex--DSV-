import tempfile
from pathlib import Path
import unittest
from phase7.simulator import Blocked
from operator_strategy.fill_replay import FillReplay
from operator_strategy.test_adapter_events import intent,event

class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'replay'
        self.r=FillReplay(self.path,intent(),initialize=True)
    def tearDown(self):self.r.close();self.tmp.cleanup()
    def test_partial_fill_reducer_integrated_and_restart_preserves_view(self):
        self.r.apply(event(1,'ACK','0'));v=self.r.apply(event(2,'PARTIAL','0.01'))
        self.assertEqual(v['confirmed_filled_lots'],'0.01');self.assertEqual(v['unresolved_lots'],'0.02')
        self.r.close();self.r=FillReplay(self.path,intent())
        self.assertEqual(self.r.store.get('view'),v)
        self.assertEqual(self.r.apply(event(3,'FILLED','0.03'))['status'],'FILLED')
    def test_duplicate_replay_has_one_effect(self):
        e=event(1,'PARTIAL','0.01');one=self.r.apply(e);chain=self.r.store.verify()
        self.assertEqual(self.r.apply(e),one);self.assertEqual(self.r.store.verify(),chain)
    def test_late_fill_or_conflict_rolls_back(self):
        self.r.apply(event(1,'CANCELLED','0'));chain=self.r.store.verify()
        with self.assertRaises(Blocked):self.r.apply(event(2,'FILLED','0.03'))
        self.assertEqual(self.r.store.verify(),chain)
    def test_gap_remains_reconciliation_required(self):
        self.assertTrue(self.r.apply(event(2,'FILLED','0.03'))['reconciliation_required'])
    def test_wrong_intent_not_adopted(self):
        changed=intent();changed['client_id']='OTHER'
        with self.assertRaises(Blocked):FillReplay(self.path,changed)
    def test_cancel_keeps_partial_exposure_and_no_execution_authority(self):
        self.r.apply(event(1,'PARTIAL','0.01'));r=self.r.apply(event(2,'CANCELLED','0.01'))
        self.assertEqual(r['confirmed_filled_lots'],'0.01');self.assertFalse(r['execution_authority'])

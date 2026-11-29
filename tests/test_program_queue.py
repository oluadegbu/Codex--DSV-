import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('program_queue', Path(__file__).resolve().parents[1] / 'tools/program_queue.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class QueueSafetyTests(unittest.TestCase):
    def setUp(self):
        self.doc = {'actions': [dict(id='A', project='DMB', owner='DMB engineering',
            priority='P0', dependencies=[], state='READY_OFFLINE',
            acceptance='reviewed evidence', evidence=[], next_action='offline review',
            approval_category='EXISTING_OFFLINE')]}

    def test_planning_cannot_release_approval_gate(self):
        self.doc['actions'][0]['approval_category'] = 'NATIVE_EXECUTION'
        self.assertEqual(module.ready_offline(self.doc), [])

    def test_blocked_dependency_is_not_ready(self):
        second = copy.deepcopy(self.doc['actions'][0])
        second.update(id='B', dependencies=['A'])
        self.doc['actions'].append(second)
        self.doc['actions'][0]['state'] = 'BLOCKED_APPROVAL'
        self.assertEqual(module.ready_offline(self.doc), [])

    def test_duplicate_rejected(self):
        self.doc['actions'] *= 2
        with self.assertRaises(ValueError): module.validate(self.doc)

    def test_cycle_rejected(self):
        self.doc['actions'][0]['dependencies'] = ['A']
        with self.assertRaises(ValueError): module.validate(self.doc)

    def test_missing_dependency_rejected(self):
        self.doc['actions'][0]['dependencies'] = ['absent']
        with self.assertRaises(ValueError): module.validate(self.doc)

    def test_unproven_completion_rejected(self):
        self.doc['actions'][0]['state'] = 'COMPLETE'
        with self.assertRaises(ValueError): module.validate(self.doc)

    def test_dati_activation_rejected(self):
        self.doc['actions'][0]['project'] = 'DATI'
        with self.assertRaises(ValueError): module.validate(self.doc)

    def test_transitive_profitability_gate_rejected(self):
        a = self.doc['actions'][0]
        a['lane'] = 'historical_profitability'
        for key, dep, lane in [('B', 'A', 'data_review'), ('C', 'B', 'execution_engineering')]:
            other = copy.deepcopy(a)
            other.update(id=key, dependencies=[dep], lane=lane)
            self.doc['actions'].append(other)
        with self.assertRaises(ValueError): module.validate(self.doc)

    def test_parallel_independent_lanes(self):
        other = copy.deepcopy(self.doc['actions'][0])
        other.update(id='B', project='DAT_MT5', lane='execution_engineering')
        self.doc['actions'][0]['lane'] = 'historical_profitability'
        self.doc['actions'].append(other)
        self.assertEqual(module.ready_offline(self.doc), ['A', 'B'])


if __name__ == '__main__': unittest.main()

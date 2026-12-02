"""Additive offline certificate; preserves all previous result files."""
import hashlib
import json
from pathlib import Path
import unittest
from operator_strategy.certify import MODULES, Recorder


def run():
    suite=unittest.TestLoader().loadTestsFromNames(('operator_strategy.test_adapter_events',)+MODULES)
    result=Recorder();suite.run(result)
    root=Path(__file__).resolve().parents[1]
    paths=('operator_strategy/adapter_events.py','operator_strategy/test_adapter_events.py',
           'operator_strategy/certify_events.py','operator_strategy/runtime.py','phase7/simulator.py')
    data={'scope':'OFFLINE_EVENT_CONTRACT_PROTOTYPE_NOT_INTEGRATED_BROKER_ADAPTER',
          'implementation_baseline':'eb37cfa9475e851aa07da297a9636c274617a355',
          'tests_run':result.testsRun,'new_event_tests':12,'previous_regressions':165,
          'passed':result.wasSuccessful(),'test_ids':sorted(result.ids),
          'source_sha256':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths},
          'broker_connected':False,'demo_authorized':False,'live_authorized':False}
    if not result.wasSuccessful(): raise RuntimeError(str(result.failures)+str(result.errors))
    raw=(json.dumps(data,indent=2,sort_keys=True)+'\n').encode()
    (root/'operator_strategy/results/adapter_verification.json').write_bytes(raw)
    print(json.dumps({'passed':True,'tests_run':result.testsRun,'sha256':hashlib.sha256(raw).hexdigest()}))

if __name__=='__main__':run()

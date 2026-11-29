"""Second bounded offline batch; never regenerate earlier certificates."""
import hashlib
import json
from pathlib import Path
import unittest
from operator_strategy.certify import Recorder
from development.certify import MODULES


def run():
    extra=('operator_strategy.test_semantics_v2','operator_strategy.test_context','operator_strategy.test_snapshots')
    suite=unittest.TestLoader().loadTestsFromNames(extra+MODULES);r=Recorder();suite.run(r)
    root=Path(__file__).resolve().parents[1]
    paths=('operator_strategy/runtime.py','operator_strategy/context.py','operator_strategy/snapshots.py',
           'operator_strategy/fill_replay.py','operator_strategy/test_semantics_v2.py','operator_strategy/test_context.py',
           'operator_strategy/test_snapshots.py','development/certify_batch_0002.py','development/test_worker.py','DEVELOPMENT_QUEUE.json')
    data={'scope':'OFFLINE_SEMANTICS_CONTEXT_AND_OWNED_PARTIAL_SNAPSHOTS',
          'baseline_commit':'3c283aa0817b0009f481a0a593d138781c5a5450','completed_actions':['DAT_MT5_DEV_0004','DAT_MT5_DEV_0005','DAT_MT5_DEV_0006'],
          'tests_run':r.testsRun,'new_tests':r.testsRun-208,'retained_tests':208,'passed':r.wasSuccessful(),
          'test_ids':sorted(r.ids),'source_sha256':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths},
          'native_worker_activated':False,'broker_connection':False,'execution_authority':False,'sealed_holdout_accessed':False}
    if not r.wasSuccessful():raise RuntimeError(str(r.failures)+str(r.errors))
    raw=(json.dumps(data,indent=2,sort_keys=True)+'\n').encode()
    (root/'development/results/batch_0002.json').write_bytes(raw)
    print(json.dumps({'passed':True,'tests_run':r.testsRun,'new_tests':r.testsRun-208,'sha256':hashlib.sha256(raw).hexdigest()}))

if __name__=='__main__':run()

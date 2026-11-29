"""One bounded offline development certification; no services or external mailboxes."""
import hashlib
import json
from pathlib import Path
import unittest
from operator_strategy.certify import Recorder

MODULES=('development.test_worker','operator_strategy.test_fill_replay',
         'operator_strategy.test_adapter_events','operator_strategy.test_runtime',
         'phase7.test_simulator','tests_phase6_2.test_readiness','phase71.test_preflight')


def run():
    suite=unittest.TestLoader().loadTestsFromNames(MODULES);result=Recorder();suite.run(result)
    root=Path(__file__).resolve().parents[1]
    paths=['DEVELOPMENT_QUEUE.json','development/queue.py','development/worker.py','development/test_worker.py',
           'development/certify.py','development/DDB_REUSE_LOCK.json','operator_strategy/fill_replay.py','operator_strategy/test_fill_replay.py']
    data={'scope':'OFFLINE_DCDL_WORKER_PREPARATION_AND_DURABLE_FILL_REPLAY',
          'baseline_commit':'ba641ddb902bbbaf62fc0c93dc8f236acbf8dea5',
          'tests_run':result.testsRun,'new_tests':result.testsRun-177,'retained_tests':177,
          'passed':result.wasSuccessful(),'test_ids':sorted(result.ids),
          'source_sha256':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths},
          'native_worker_activated':False,'external_directives_dispatched':False,
          'persistent_polling_active':False,'credentials_enrolled':False,'broker_execution_authority':False}
    if not result.wasSuccessful():raise RuntimeError(str(result.failures)+str(result.errors))
    dest=root/'development/results';dest.mkdir(exist_ok=True)
    raw=(json.dumps(data,indent=2,sort_keys=True)+'\n').encode()
    (dest/'offline_batch.json').write_bytes(raw)
    print(json.dumps({'passed':True,'tests_run':result.testsRun,'new_tests':result.testsRun-177,'result_sha256':hashlib.sha256(raw).hexdigest()}))

if __name__=='__main__':run()

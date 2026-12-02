"""Publication reconciliation plus purposeful offline continuation; prior results frozen."""
import hashlib,json,unittest
from pathlib import Path
from operator_strategy.certify import Recorder
from development.certify import MODULES


def run():
    extra=('execution_lab.test_facade','execution_lab.test_batch3','operator_strategy.test_semantics_v2','operator_strategy.test_context','operator_strategy.test_snapshots')
    suite=unittest.TestLoader().loadTestsFromNames(extra+MODULES);r=Recorder();suite.run(r)
    root=Path(__file__).resolve().parents[1]
    paths=['execution_lab/facade.py','execution_lab/test_facade.py','execution_lab/watchdog.py','development/test_worker.py','DEVELOPMENT_QUEUE.json','development/certify_batch_0004.py']
    data={'scope':'OFFLINE_UNIFIED_FACADE_FAULTS_AND_PUBLICATION_RECONCILIATION','baseline_commit':'4f2df4637a764c86e246d15668e006848f668140',
          'completed_actions':['DAT_MT5_DEV_0018','DAT_MT5_DEV_0019'],'tests_run':r.testsRun,'new_tests':r.testsRun-299,'retained_tests':299,'passed':r.wasSuccessful(),
          'test_ids':sorted(r.ids),'source_sha256':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths},
          'broker_connected':False,'native_worker_activated':False,'financial_authority':False}
    if not r.wasSuccessful():raise RuntimeError(str(r.failures)+str(r.errors))
    raw=(json.dumps(data,indent=2,sort_keys=True)+'\n').encode();(root/'development/results/batch_0004.json').write_bytes(raw)
    print(json.dumps({'passed':True,'tests_run':r.testsRun,'new_tests':r.testsRun-299,'sha256':hashlib.sha256(raw).hexdigest()}))

if __name__=='__main__':run()

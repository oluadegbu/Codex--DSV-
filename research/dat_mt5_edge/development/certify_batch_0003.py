"""Bounded batch 0003 verification; earlier certificates are never overwritten."""
import hashlib
import json
from pathlib import Path
import unittest
from operator_strategy.certify import Recorder
from development.certify import MODULES


def run():
    extra=('execution_lab.test_batch3','operator_strategy.test_semantics_v2','operator_strategy.test_context','operator_strategy.test_snapshots')
    suite=unittest.TestLoader().loadTestsFromNames(extra+MODULES);r=Recorder();suite.run(r)
    root=Path(__file__).resolve().parents[1]
    paths=[p.relative_to(root).as_posix() for p in sorted((root/'execution_lab').glob('*.py'))]
    paths+=['development/certify_batch_0003.py','development/test_worker.py','DEVELOPMENT_QUEUE.json','phase71/ReadOnlyDemoPreflight.mq5']
    data={'scope':'OFFLINE_CANCEL_MARGIN_FX_INVENTORY_WATCHDOG_NATIVE_PREPARATION',
          'baseline_commit':'ff3ff996e4c42988030a9d554f6db379f3679add',
          'completed_actions':['DAT_MT5_DEV_%04d'%n for n in range(7,12)],
          'tests_run':r.testsRun,'new_tests':r.testsRun-248,'retained_tests':248,'passed':r.wasSuccessful(),
          'test_ids':sorted(r.ids),'source_sha256':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths},
          'native_compilation_verified':False,'native_watchdog_deployed':False,'broker_connected':False,
          'execution_authority':False,'persistent_worker_activated':False,'historical_data_processed':False}
    if not r.wasSuccessful():raise RuntimeError(str(r.failures)+str(r.errors))
    raw=(json.dumps(data,indent=2,sort_keys=True)+'\n').encode();(root/'development/results/batch_0003.json').write_bytes(raw)
    print(json.dumps({'passed':True,'tests_run':r.testsRun,'new_tests':r.testsRun-248,'sha256':hashlib.sha256(raw).hexdigest()}))

if __name__=='__main__':run()

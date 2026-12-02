"""Reproducible offline evidence; does not overwrite any earlier certificate."""
import hashlib
import json
from pathlib import Path
import unittest

MODULES=('operator_strategy.test_runtime','phase7.test_simulator',
         'tests_phase6_2.test_readiness','phase71.test_preflight')

class Recorder(unittest.TestResult):
    def __init__(self):
        super().__init__();self.ids=[]
    def startTest(self,test):
        self.ids.append(test.id());super().startTest(test)

def run():
    suite=unittest.TestLoader().loadTestsFromNames(MODULES);result=Recorder();suite.run(result)
    root=Path(__file__).resolve().parents[1]
    paths=('operator_strategy/runtime.py','operator_strategy/test_runtime.py',
           'operator_strategy/example.json','operator_strategy/certify.py','phase7/simulator.py')
    data={'scope':'OFFLINE_SYNTHETIC_ENGINEERING_ONLY_NOT_BROKER_OR_PROFITABILITY_CERTIFICATION',
          'implementation_baseline':'e55c41215c15a1ec0f623acdbc16a0078ec70296',
          'tests_run':result.testsRun,'new_strategy_tests':sum(i.startswith('operator_strategy.') for i in result.ids),
          'existing_regression_tests':sum(not i.startswith('operator_strategy.') for i in result.ids),
          'passed':result.wasSuccessful(),'test_ids':sorted(result.ids),
          'failures':[test.id() for test,_ in result.failures], 'errors':[test.id() for test,_ in result.errors],
          'source_sha256':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths},
          'broker_connected':False,'demo_authorized':False,'live_authorized':False,
          'research_edge_certified':False,'native_compilation_verified':False}
    if not result.wasSuccessful():
        raise RuntimeError(json.dumps(data))
    dest=root/'operator_strategy/results';dest.mkdir(exist_ok=True)
    raw=(json.dumps(data,indent=2,sort_keys=True)+'\n').encode()
    (dest/'offline_verification.json').write_bytes(raw)
    print(json.dumps({'tests_run':result.testsRun,'passed':True,'result_sha256':hashlib.sha256(raw).hexdigest()}))

if __name__=='__main__':run()

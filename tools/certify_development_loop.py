"""One bounded offline DCDL cycle; no network/native workers/operational keys."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'src')]
from ddb_tests.test_development_loop import DevelopmentLoopTests
from dci.master.document_bridge import sha, Worker, verified_snapshot
from dci.master.development_loop import FixtureMailboxBackend


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output/'unittest.log').open('x') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(DevelopmentLoopTests))
    if not result.wasSuccessful(): raise SystemExit('Offline tests failed; evidence retained')
    lab = DevelopmentLoopTests()
    lab.setUp()
    try:
        lab.seed_both()
        first = lab.loop.dispatch(lab.now)
        trace = []
        manifests = {}
        for manifest, directive in first:
            _, report = lab.execute(manifest)
            manifests[sha(manifest)] = manifest
            trace.append({'manifest': manifest, 'signed_directive': directive,
                          'signed_synthetic_report': report})
            lab.loop.seed(manifest['worker_id'], report, lab.now)
        for manifest, directive in lab.loop.dispatch(lab.now):
            _, report = lab.execute(manifest)
            manifests[sha(manifest)] = manifest
            trace.append({'manifest': manifest, 'signed_directive': directive,
                          'signed_synthetic_report': report})
            lab.loop.seed(manifest['worker_id'], report, lab.now)
        for worker in lab.sup:
            lab.sup[worker].flush(lab.now)
            agent = Worker(lab.work[worker], FixtureMailboxBackend(lab.work[worker], manifests))
            agent.poll(lab.now)
            agent.apply_reviews(lab.now)
            verified_snapshot(lab.branches[worker].files, lab.policies[worker], lab.now)
        hashes = lab.loop.export_mailboxes(args.output/'mailboxes', lab.now)
        summary = {'mode': 'OFFLINE_SIMULATION_NOT_NATIVE_CERTIFICATION',
            'tests_run': result.testsRun, 'tests_passed': result.testsRun,
            'logical_workers': 2, 'initial_parallel_claims': len(first),
            'synthetic_completions': len(trace),
            'native_executions': 0, 'GitHub_network_calls': 0,
            'operational_signers_enrolled': 0, 'notification_delivery': 'DISABLED',
            'synthetic_logical_time': lab.now,
            'public_fixture_policies': {w: p.body for w, p in lab.policies.items()},
            'signed_branch_snapshots': {w: b.files for w, b in lab.branches.items()},
            'next_dispatch': lab.loop.dispatch(lab.now),
            'audit_valid': True, 'real_master_actions_completed': 0,
            'mailbox_hashes': hashes, 'projection': lab.loop.projection(),
            'source_sha256': {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
                 for p in ['src/dci/master/development_loop.py',
                           'ddb_tests/test_development_loop.py', 'tools/certify_development_loop.py']}}
        lab.planner.store.verify_audit()
        for node in [*lab.sup.values(), *lab.work.values()]: node.store.verify_audit()
        (args.output/'SIGNED_SYNTHETIC_CYCLES.json').write_text(json.dumps(trace, indent=2)+'\n')
        (args.output/'CERTIFICATION.json').write_text(json.dumps(summary, indent=2)+'\n')
        print(json.dumps({k: summary[k] for k in ['mode', 'tests_run', 'synthetic_completions',
              'native_executions', 'audit_valid', 'next_dispatch']}))
    finally: lab.tearDown()


if __name__ == '__main__': main()

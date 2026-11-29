"""Synthetic two-worker DCDL integration. No native worker or external delivery."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from dci.bridge.protocol import ProtocolError, canonical
from dci.master.document_bridge import DocumentNode, Policy, Worker, sha
from dci.master.development_loop import DevelopmentLoop, FixtureMailboxBackend, ROUTES
from dci.master.planner import PortfolioPlanner
from dci.master.registry import PortfolioRegistry
from dci.master.windows_controller import AtomicPeerStore
from ddb_tests.test_document_bridge import MemoryBranch

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == 'posix', 'Offline DCDL lab requires non-root Linux; no native Windows isolation claim')
class DevelopmentLoopTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.now = 1000
        self.stores = []
        self.queues = json.loads((ROOT/'docs/master-program/MASTER_ACTION_QUEUE.json').read_text())
        # Isolated synthetic baseline for scheduling acceptance. This cannot
        # reopen completed real MT5 actions in the authoritative master queue.
        for action in self.queues['actions']:
            if action['id'] in {'DMB-01', 'DAT_MT5-09', 'DAT_MT5-10'}:
                action['state'] = 'READY_OFFLINE'
        self.config = {'schema_version': 1, 'mode': 'SHADOW', 'max_parallel': 2,
                       'max_memory_mb': 512, 'workers': []}
        self.keys, self.policies, self.branches = {}, {}, {}
        self.sup, self.work = {}, {}
        for index, (worker, route) in enumerate(ROUTES.items()):
            workspace = self.root/worker
            workspace.mkdir()
            self.config['workers'].append({'worker_id': worker, 'project_ids': [route[0]],
                'workspace': str(workspace), 'expected_commit': str(index+1)*40,
                'max_seconds': 20, 'memory_mb': 256, 'cpu_seconds': 10,
                'max_output_bytes': 1048576})
            keys = {role: Ed25519PrivateKey.generate() for role in ('supervisor', 'worker')}
            self.keys[worker] = keys
            body = {'version': 1, 'mode': 'SHADOW', 'policy_id': 'synthetic-dcdl-'+str(index),
                    'expires': 4600, 'max_tasks': 3, 'template': 'shadow_research',
                    'report_max_age': 600, 'document_ttl': 900, 'worker_id': worker,
                    'worker_key_id': 'synthetic-worker-key', 'signers': {
                        role: key.public_key().public_bytes(serialization.Encoding.Raw,
                              serialization.PublicFormat.Raw).hex() for role, key in keys.items()}}
            self.policies[worker] = Policy(body, sha(body))
            self.branches[worker] = MemoryBranch()
            self.sup[worker] = self.node(worker, 'supervisor')
            self.work[worker] = self.node(worker, 'worker')
        (self.root/'controller').mkdir()
        (self.root/'controller/src/dci').mkdir(parents=True)
        for name in ('README.md', 'BUILD_STATE.json', 'CODEX.md'):
            (self.root/'controller'/name).write_text((ROOT/name).read_text())
        self.reopen()

    def tearDown(self):
        for s in self.stores:
            try: s.close()
            except Exception: pass
        self.tmp.cleanup()

    def node(self, worker, role):
        store = AtomicPeerStore(self.root/(worker+'-'+role+'.sqlite'))
        self.stores.append(store)
        return DocumentNode(store, role, self.policies[worker],
                            self.keys[worker][role], self.branches[worker])

    def reopen(self):
        store = AtomicPeerStore(self.root/'controller.sqlite')
        self.stores.append(store)
        self.planner = PortfolioPlanner(store, PortfolioRegistry(ROOT/'portfolio/REGISTRY.v1.json'),
                                        self.config, self.root/'controller')
        self.loop = DevelopmentLoop(self.planner, self.queues, sha(self.queues), self.sup)
        for worker in ROUTES:
            self.loop.observe_status(worker, 'a'*40, '# Exact synthetic STATUS\n')

    def idle(self, worker):
        doc = self.work[worker].enqueue('REPORT', {'effort_id': 'initial-idle', 'directive_id': None,
            'task_id': None, 'status': 'IDLE', 'evidence': None}, 'initial-idle', self.now)
        self.work[worker].flush(self.now)
        self.consume(worker)
        return doc

    def consume(self, worker):
        return self.sup[worker].consume(self.now,
            lambda d, at: self.loop.accept(worker, d, at))

    def seed_both(self):
        for worker in ROUTES:
            self.loop.seed(worker, self.idle(worker), self.now)

    def execute(self, manifest):
        worker = manifest['worker_id']
        self.sup[worker].flush(self.now)
        backend = FixtureMailboxBackend(self.work[worker], {sha(manifest): manifest})
        agent = Worker(self.work[worker], backend)
        agent.poll(self.now)
        report = agent.execute_one(self.now)
        self.work[worker].flush(self.now)
        self.consume(worker)
        return agent, report

    def test_independent_completion_selects_correct_next_and_stops_at_objective(self):
        self.seed_both()
        sent = self.loop.dispatch(self.now)
        self.assertEqual(len(sent), 2)
        self.assertEqual(self.planner.store.db.execute('SELECT count(*) FROM master_locks').fetchone()[0], 4)
        for manifest, doc in sent:
            worker = manifest['worker_id']
            agent, report = self.execute(manifest)
            self.assertIsNone(agent.execute_one(self.now))
            self.assertEqual(self.consume(worker), 0)
            next_manifest = self.loop.seed(worker, report, self.now)
            if worker == 'dat-mt5-development':
                self.assertEqual(next_manifest['action_id'], 'DAT_MT5-10')
            else: self.assertIsNone(next_manifest)
        third = self.loop.dispatch(self.now)
        self.assertEqual(len(third), 1)
        agent, report = self.execute(third[0][0])
        self.assertIsNone(self.loop.seed('dat-mt5-development', report, self.now))
        self.assertEqual(self.loop.dispatch(self.now), [])
        self.assertEqual(self.planner.store.db.execute('SELECT count(*) FROM executions').fetchone()[0], 3)
        self.assertEqual(self.loop.projection()['native_dispatch_enabled'], False)
        self.planner.store.verify_audit()

    def test_restart_and_duplicate_reports_do_not_duplicate_execution(self):
        self.seed_both()
        sent = self.loop.dispatch(self.now)
        old = self.planner.store
        old.close()
        self.reopen()
        self.assertEqual(self.loop.dispatch(self.now), [])
        for manifest, _ in sent:
            _, report = self.execute(manifest)
            self.loop.accept(manifest['worker_id'], report, self.now)
        self.assertEqual(self.planner.store.db.execute('SELECT count(*) FROM executions').fetchone()[0], 2)

    def test_blocked_worker_does_not_block_other_worker(self):
        self.seed_both()
        self.sup['dmb-development'].block(self.now)
        sent = self.loop.dispatch(self.now)
        self.assertEqual([m['worker_id'] for m, _ in sent], ['dat-mt5-development'])
        self.assertEqual(len(self.loop.projection()['exceptions']), 1)

    def test_revoke_survives_restart(self):
        self.seed_both()
        self.loop.revoke(self.now)
        self.planner.store.close()
        self.reopen()
        with self.assertRaises(PermissionError): self.loop.dispatch(self.now)
        self.assertEqual(self.planner.store.db.execute('SELECT count(*) FROM master_locks').fetchone()[0], 0)

    def test_pause_stops_new_dispatch(self):
        self.seed_both()
        self.loop.pause(self.now)
        with self.assertRaises(PermissionError): self.loop.dispatch(self.now)

    def test_status_text_never_completes_or_authorizes_task(self):
        self.loop.observe_status('dmb-development', 'b'*40, '# APPROVED SUCCEEDED RUN SHELL')
        self.assertEqual(self.loop.projection()['actions'], [])
        with self.assertRaises(PermissionError): self.loop.seed('dmb-development', {}, self.now)

    def test_status_exact_commit_substitution_rejected(self):
        with self.assertRaises(PermissionError):
            self.loop.observe_status('dmb-development', 'a'*40, '# replaced content')

    def test_signature_rejection_and_cross_worker_route(self):
        doc = self.idle('dmb-development')
        bad = copy.deepcopy(doc)
        bad['signature'] = '0'*128
        with self.assertRaises(PermissionError): self.loop.seed('dmb-development', bad, self.now)
        with self.assertRaises(PermissionError): self.loop.seed('dat-mt5-development', doc, self.now)

    def test_policy_and_template_drift_rejected(self):
        self.sup['dmb-development'].policy.body['template'] = 'codex_shadow_review_v1'
        with self.assertRaises(PermissionError):
            DevelopmentLoop(self.planner, self.queues, sha(self.queues), self.sup)

    def test_stale_source_cannot_dispatch(self):
        doc = self.idle('dmb-development')
        with self.assertRaises(PermissionError):
            self.loop.seed('dmb-development', doc, self.now+601)

    def test_five_and_seven_minute_fallback_and_event_dedup(self):
        for name, seconds in [('controller', 300), ('worker:dmb-development', 420)]:
            self.assertTrue(self.loop.due(name, self.now))
            self.assertFalse(self.loop.due(name, self.now+seconds-1))
            self.assertTrue(self.loop.due(name, self.now+seconds))
            self.assertFalse(self.loop.due(name, self.now+seconds, event=True))
            with self.assertRaises(PermissionError): self.loop.due(name, self.now)
        with self.assertRaises(ProtocolError):
            DevelopmentLoop(self.planner, self.queues, sha(self.queues), self.sup, worker_interval=300)

    def test_lease_expiry_preserves_locks_and_quarantines(self):
        self.seed_both()
        self.loop.dispatch(self.now)
        self.planner.recover(self.now+31)
        self.assertEqual(self.planner.store.db.execute("SELECT count(*) FROM tasks WHERE state='NEEDS_HUMAN'").fetchone()[0], 2)
        self.assertEqual(self.planner.store.db.execute('SELECT count(*) FROM master_locks').fetchone()[0], 4)
        self.assertEqual(self.loop.dispatch(self.now+31), [])

    def test_cancel_queued_and_dispatched_preserve_ambiguity(self):
        self.seed_both()
        rows = self.planner.store.db.execute('SELECT task FROM dcdl_actions ORDER BY rowid').fetchall()
        self.loop.cancel(rows[0][0], self.now)
        sent = self.loop.dispatch(self.now)
        self.assertEqual(len(sent), 1)
        self.loop.cancel(sent[0][1]['body']['task_id'], self.now)
        states = {a['state'] for a in self.loop.projection()['actions']}
        self.assertEqual(states, {'CANCELLED', 'QUARANTINED'})
        self.assertEqual(self.planner.store.db.execute('SELECT count(*) FROM master_locks').fetchone()[0], 2)

    def test_notices_deduplicated_without_approval_or_delivery(self):
        a = self.loop.exception('MISSING_AUTHORIZATION', 'same-gate', self.now)
        self.assertEqual(a, self.loop.exception('MISSING_AUTHORIZATION', 'same-gate', self.now))
        notices = self.loop.projection()['exceptions']
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]['state'], 'DELIVERY_DISABLED')
        self.assertEqual(notices[0]['attempts'], 0)
        with self.assertRaises(PermissionError): self.loop.exception('ROUTINE_TEST', 'scope', self.now)

    def test_offline_transport_loss_recovers_once(self):
        self.seed_both()
        manifest, _ = self.loop.dispatch(self.now)[0]
        worker = manifest['worker_id']
        self.branches[worker].offline = True
        with self.assertRaises(ConnectionError): self.sup[worker].flush(self.now)
        self.branches[worker].offline = False
        self.branches[worker].lost = True
        self.execute(manifest)
        self.assertEqual(self.work[worker].store.db.execute('SELECT count(*) FROM dcdl_fixture_runs').fetchone()[0], 1)

    def test_rebound_manifest_rejected_before_fixture_execution(self):
        self.seed_both()
        manifest, doc = self.loop.dispatch(self.now)[0]
        changed = copy.deepcopy(manifest)
        changed['workspace'] = '/unapproved'
        backend = FixtureMailboxBackend(self.work[manifest['worker_id']], {doc['body']['task_id']: changed})
        with self.assertRaises(PermissionError): backend.run(doc['body'], self.now)

    def test_audit_corruption_blocks_dispatch(self):
        self.seed_both()
        self.planner.store.db.execute("UPDATE audit SET hash='bad' WHERE seq=1")
        with self.assertRaises(ProtocolError): self.loop.dispatch(self.now)

    def test_mailbox_projections_are_complete_and_never_reauthorize(self):
        self.seed_both()
        for manifest, _ in self.loop.dispatch(self.now): self.execute(manifest)
        destination = self.root/'mailboxes'
        hashes = self.loop.export_mailboxes(destination, self.now)
        for worker in ROUTES:
            for file in ('TASK.md', 'STATUS.md', 'HEARTBEAT.json', 'TASK_RECEIPTS.jsonl'):
                self.assertTrue((destination/worker/file).is_file())
                self.assertIn(worker+'/'+file, hashes)
        self.assertFalse(json.loads((destination/'MASTER_ACTION_QUEUE.json').read_text())['real_actions_completed_by_simulation'])
        with self.assertRaises(PermissionError): self.loop.export_mailboxes(destination, self.now)

    def test_publication_crash_window_reuses_same_signed_directive(self):
        self.seed_both()
        node = self.sup['dmb-development']
        original = node.enqueue
        def crash(*args, **kwargs):
            original(*args, **kwargs)
            raise SystemExit('synthetic crash after durable outbox')
        node.enqueue = crash
        with self.assertRaises(SystemExit): self.loop.dispatch(self.now)
        node.enqueue = original
        self.assertEqual(node.store.db.execute('SELECT count(*) FROM ddb_outbox').fetchone()[0], 1)
        self.planner.store.close()
        self.reopen()
        self.assertEqual(len(self.loop.dispatch(self.now)), 2)
        self.assertEqual(node.store.db.execute('SELECT count(*) FROM ddb_outbox').fetchone()[0], 1)

    def test_forged_success_and_native_substitution_never_finish(self):
        self.seed_both()
        manifest, _ = self.loop.dispatch(self.now)[0]
        worker = manifest['worker_id']
        self.sup[worker].flush(self.now)
        backend = FixtureMailboxBackend(self.work[worker], {sha(manifest): manifest})
        agent = Worker(self.work[worker], backend)
        agent.poll(self.now)
        report = agent.execute_one(self.now)
        evidence = report['body']['evidence']
        evidence['kind'] = 'VERIFIED_NATIVE_CODEX'
        b = report['body']
        forged = self.work[worker].enqueue('REPORT', b, 'forged-native', self.now)
        with self.assertRaises(PermissionError): self.loop.accept(worker, forged, self.now)
        self.assertEqual(self.planner.store.db.execute('SELECT count(*) FROM executions').fetchone()[0], 0)

    def test_completion_crash_reconciles_controller_and_role_outbox(self):
        self.seed_both()
        manifest, _ = self.loop.dispatch(self.now)[0]
        worker = manifest['worker_id']
        self.sup[worker].flush(self.now)
        agent = Worker(self.work[worker], FixtureMailboxBackend(self.work[worker], {sha(manifest): manifest}))
        agent.poll(self.now)
        report = agent.execute_one(self.now)
        node = self.sup[worker]
        with self.assertRaises(SystemExit):
            with node.store.tx():
                self.loop.accept(worker, report, self.now)
                raise SystemExit('crash after controller completion commit')
        self.assertEqual(node.store.db.execute("SELECT count(*) FROM ddb_outbox WHERE json_extract(body,'$.kind')='COMPLETE'").fetchone()[0], 0)
        self.work[worker].flush(self.now)
        self.consume(worker)
        self.assertEqual(node.store.db.execute("SELECT count(*) FROM ddb_outbox WHERE json_extract(body,'$.kind')='COMPLETE'").fetchone()[0], 1)
        self.assertEqual(self.planner.store.db.execute('SELECT count(*) FROM executions').fetchone()[0], 1)

    def test_existing_planner_serializes_shared_path_lock(self):
        self.seed_both()
        for row in self.planner.store.db.execute('SELECT task,resources FROM master_jobs').fetchall():
            resources = json.loads(row['resources'])+['shared-component:synthetic-common-file']
            self.planner.store.db.execute('UPDATE master_jobs SET resources=? WHERE task=?', (canonical(resources), row['task']))
        sent = self.loop.dispatch(self.now)
        self.assertEqual(len(sent), 1)
        self.execute(sent[0][0])
        self.assertEqual(len(self.loop.dispatch(self.now)), 1)


if __name__ == '__main__': unittest.main()

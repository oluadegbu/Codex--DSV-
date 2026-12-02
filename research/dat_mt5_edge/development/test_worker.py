import copy
import json
from pathlib import Path
import tempfile
import sqlite3
import unittest
from unittest.mock import patch

from development.queue import next_action, validate_queue
from development.worker import OfflineWorker
from dci.bridge.protocol import ProtocolError, validate
from dci.master.windows_protocol import PeerKey, sign
from dci.bridge.runner import Runner

T=1735776000


def action(name='DAT_MT5_TEST_001',**kw):
    a=dict(action_id=name,objective='Offline fixture engineering',priority='P0',dependencies=[],state='READY',
           authorized_scope=['OFFLINE_IMPLEMENTATION','SYNTHETIC_TESTS'],acceptance_criteria=['Tests pass'],
           evidence_requirements=['Reproducible tests'],approval_classification='AUTHORIZED_LOCAL_OFFLINE',
           estimated_effort='one bounded cycle',next_executable_action='Run fixed fixture checks',evidence=[])
    a.update(kw);return a


class QueueTests(unittest.TestCase):
    def test_blocked_research_does_not_block_engineering(self):
        research=action('DAT_RESEARCH',state='NEEDS_HUMAN',approval_classification='HUMAN_FOREGROUND')
        a=action();self.assertEqual(next_action([research,a]),a)

    def test_priority_dependency_and_completed_actions(self):
        done=action('DONE',state='COMPLETE',evidence=['published result'])
        a=action('A',dependencies=['DONE']);b=action('B',priority='P1')
        self.assertEqual(next_action([done,b,a])['action_id'],'A')
        self.assertIsNone(next_action([done]))

    def test_invalid_cycles_or_unknown_dependencies(self):
        for items in ([action(dependencies=['MISSING'])],[action('A',dependencies=['B']),action('B',dependencies=['A'])]):
            with self.assertRaises(ProtocolError):validate_queue(items)

    def test_ids_scope_and_completed_state_immutable(self):
        a=action();b=copy.deepcopy(a);b['objective']='Different scope'
        with self.assertRaises(ProtocolError):validate_queue([b],[a])
        done=action(state='COMPLETE',evidence=['evidence'])
        with self.assertRaises(ProtocolError):validate_queue([a],[done])
        with self.assertRaises(ProtocolError):validate_queue([a,a])

    def test_authority_or_protected_scope_cannot_be_selected(self):
        for k,v in [('approval_classification','GATE_B'),('authorized_scope',['BROKER_ORDERS'])]:
            self.assertIsNone(next_action([action(**{k:v})]))

    def test_published_backlog_selects_independent_next_task(self):
        q=json.loads((Path(__file__).resolve().parents[1]/'DEVELOPMENT_QUEUE.json').read_text())
        rows=validate_queue(q['actions'])
        self.assertEqual(next_action(q['actions'])['action_id'],'DAT_MT5_DEV_0018')
        self.assertEqual(rows['DAT_MT5_DEV_0012']['state'],'NEEDS_HUMAN')
        self.assertEqual(sum(a['state']=='COMPLETE' for a in q['actions']),11)

    def test_upstream_DDB_files_match_pinned_blobs(self):
        import hashlib
        root=Path(__file__).resolve().parents[1]
        lock=json.loads((Path(__file__).with_name('DDB_REUSE_LOCK.json')).read_text())
        for f in lock['files']:
            b=(root/f['path']).read_bytes()
            self.assertEqual(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),f['git_sha'])

    def test_missing_completion_evidence_rejected(self):
        with self.assertRaises(ProtocolError):validate_queue([action(state='COMPLETE')])


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        (self.root/'src/dci').mkdir(parents=True);(self.root/'CODEX.md').write_text('Synthetic offline workspace marker')
        self.w=OfflineWorker(self.root/'lab.sqlite',self.root,[action()])

    def tearDown(self):self.w.close();self.tmp.cleanup()

    def claim(self):
        self.w.enqueue_local('DAT_MT5_TEST_001',T);return self.w.claim(T+1)

    def evidence(self,task):
        row=self.w.store.db.execute('SELECT digest FROM dat_local_binding WHERE task=?',(task['id'],)).fetchone()
        return dict(task_id=task['id'],correlation_id=task['correlation'],scope_digest=row['digest'],owner=self.w.owner,
                    implementation_commit='0'*40,tests=['SYNTHETIC_TEST_REFERENCE_NOT_REAL_COMMIT'],passed=True)

    def test_claim_finish_receipt_uses_existing_DDB_result(self):
        task=self.claim();r=self.w.finish(task,T+2,self.evidence(task))
        self.assertEqual(len(r),1);validate(r[0],'runner',T+2)
        self.assertEqual(r[0]['task_id'],task['id']);self.assertEqual(r[0]['payload']['state'],'SUCCEEDED')
        self.assertIsNone(self.w.claim(T+3))

    def test_duplicate_task_cannot_execute_again(self):
        task=self.claim();self.w.finish(task,T+2,self.evidence(task))
        with self.assertRaises(ProtocolError):self.w.enqueue_local(task['id'],T+3)
        with self.assertRaises(RuntimeError):self.w.finish(task,T+3,self.evidence(task))
        self.assertEqual(len(self.w.receipts()),1)

    def test_atomic_claim_workspace_reserved_across_connections(self):
        task=self.claim();other=OfflineWorker(self.root/'lab.sqlite',self.root,[action()])
        try:self.assertIsNone(other.claim(T+2))
        finally:other.close()
        self.assertEqual(task['attempts'],1)

    def test_crash_expired_lease_is_not_blindly_retried(self):
        task=self.claim();self.w.close();self.w=OfflineWorker(self.root/'lab.sqlite',self.root,[action()])
        self.assertIsNone(self.w.claim(T+32))
        self.assertEqual(self.w.store.task(task['id'])['state'],'NEEDS_HUMAN')
        with self.assertRaises(RuntimeError):self.w.finish(task,T+32,self.evidence(task))

    def test_database_outside_workspace_rejected(self):
        with self.assertRaises(PermissionError):OfflineWorker(self.root.parent/'forbidden.sqlite',self.root,[action()])

    def test_wrong_workspace_or_owner_rejected(self):
        with self.assertRaises(ProtocolError):OfflineWorker(self.root/'lab.sqlite',self.root,[action()],owner='different_owner')

    def test_expired_task_not_claimed(self):
        self.w.enqueue_local('DAT_MT5_TEST_001',T,ttl=2)
        self.assertIsNone(self.w.claim(T+3));self.assertEqual(self.w.store.task('DAT_MT5_TEST_001')['state'],'EXPIRED')

    def test_pause_cancel_and_revoke_prevent_completion(self):
        task=self.claim();self.w.pause(T+2)
        with self.assertRaises(PermissionError):self.w.finish(task,T+3,self.evidence(task))
        self.w.cancel(task['id'],T+4,revoke=True)
        with self.assertRaises(PermissionError):self.w.finish(task,T+5,self.evidence(task))

    def test_cancel_before_claim(self):
        self.w.enqueue_local('DAT_MT5_TEST_001',T);self.w.cancel('DAT_MT5_TEST_001',T+1)
        self.assertIsNone(self.w.claim(T+2))

    def test_report_task_correlation_required(self):
        task=self.claim();ev=self.evidence(task);ev['correlation_id']='WRONG'
        with self.assertRaises(ProtocolError):self.w.finish(task,T+2,ev)

    def test_result_mailbox_message_cannot_be_submitted_as_task(self):
        task=self.claim();result=self.w.finish(task,T+2,self.evidence(task))[0]
        with self.assertRaises(ProtocolError):self.w.store.submit('runner',result,T+3)
        self.assertIsNone(self.w.claim(T+3))

    def test_signed_notice_uses_upstream_auth_but_never_dispatches_native_work(self):
        key=PeerKey('synthetic_dat','synthetic_ephemeral',T+60,b'F'*32)
        packet=sign(key,'controller_to_worker','START',1,{'task':'fixture_only'},T,message_id='synthetic_notice')
        with self.assertRaises(PermissionError):self.w.receive_signed(key,packet,T)
        packet['mac']='0'*64
        with self.assertRaises(PermissionError):self.w.receive_signed(key,packet,T)
        self.assertIsNone(self.w.claim(T+1))

    def test_before_start_unavailable_retries_are_bounded_upstream(self):
        self.w.enqueue_local('DAT_MT5_TEST_001',T)
        # No hands adapter: upstream proves no operation started, then permits max 3 attempts.
        self.w.runner.tick(T);self.w.runner.tick(T+2);self.w.runner.tick(T+6)
        task=self.w.store.task('DAT_MT5_TEST_001')
        self.assertEqual(task['attempts'],3);self.assertEqual(task['state'],'NEEDS_HUMAN')

    def test_unknown_or_financial_action_rejected(self):
        with self.assertRaises(PermissionError):self.w.enqueue_local('SEND_BROKER_ORDER',T)

    def test_completion_advances_next_local_action_after_restart(self):
        self.w.close()
        a=action();b=action('DAT_MT5_TEST_002',dependencies=[a['action_id']])
        self.w=OfflineWorker(self.root/'two.sqlite',self.root,[a,b])
        task=self.claim();self.w.finish(task,T+2,self.evidence(task))
        self.assertEqual(next_action(self.w.backlog())['action_id'],b['action_id'])
        self.w.close();self.w=OfflineWorker(self.root/'two.sqlite',self.root,[a,b])
        self.assertEqual(next_action(self.w.backlog())['action_id'],b['action_id'])

    def test_completion_race_with_pause_is_blocked_inside_transaction(self):
        task=self.claim();original=self.w.runner.finish
        def paused_before_commit(t,now,ev):
            self.w.pause(now)
            return original(t,now,ev)
        with patch.object(self.w.runner,'finish',side_effect=paused_before_commit):
            with self.assertRaises(sqlite3.IntegrityError):self.w.finish(task,T+2,self.evidence(task))
        self.assertEqual(self.w.receipts(),[])

    def test_no_network_or_process_in_synthetic_cycle(self):
        with patch('socket.socket',side_effect=AssertionError('network forbidden')),patch('subprocess.Popen',side_effect=AssertionError('process forbidden')):
            task=self.claim();self.w.finish(task,T+2,self.evidence(task))

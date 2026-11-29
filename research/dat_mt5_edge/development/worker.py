"""Worker-side OFFLINE lab over unchanged pinned DDB store/Runner/signatures.

No dispatcher, background thread, network, command/prompt executor or production
mailbox. External signed packets cannot enable a DAT native template.
"""
import hashlib
import json
from pathlib import Path

from dci.bridge.protocol import ProtocolError, canonical, identifier, validate
from dci.bridge.store import BridgeStore
from dci.bridge.runner import Runner
from dci.master.windows_protocol import verify
from development.queue import next_action, validate_queue


class OfflineWorker:
    def __init__(self,db,workspace,items,*,owner='dat_mt5_offline'):
        identifier(owner)
        self.workspace=Path(workspace).resolve(strict=True);self.owner=owner
        self.items=validate_queue(items)
        db=Path(db)
        if db.is_symlink() or self.workspace not in db.resolve().parents:raise PermissionError('dedicated database must remain in isolated workspace')
        self.store=BridgeStore(db)
        try:
            if self.store.db.execute("SELECT 1 FROM meta WHERE key='dmb_version'").fetchone():raise PermissionError('master DMB store is not a local worker lab')
            self.runner=Runner(self.store,self.workspace)
            binding=hashlib.sha256(canonical({'workspace':str(self.workspace),'owner':owner}).encode()).hexdigest()
            with self.store.tx():
                self.store.db.execute('CREATE TABLE IF NOT EXISTS dat_local_binding(task TEXT PRIMARY KEY,action TEXT,digest TEXT,cancelled INTEGER DEFAULT 0,revoked INTEGER DEFAULT 0)')
                self.store.db.execute('CREATE TABLE IF NOT EXISTS dat_workspace(id INTEGER PRIMARY KEY CHECK(id=1),binding TEXT,owner TEXT,task TEXT)')
                self.store.db.execute('''CREATE TRIGGER IF NOT EXISTS dat_finish_scope BEFORE INSERT ON executions
                    WHEN (SELECT value FROM meta WHERE key='paused')='1'
                      OR NOT EXISTS (SELECT 1 FROM dat_local_binding WHERE task=NEW.task AND cancelled=0 AND revoked=0)
                      OR NOT EXISTS (SELECT 1 FROM dat_workspace WHERE id=1 AND task=NEW.task)
                    BEGIN SELECT RAISE(ABORT,'local scope revoked/paused/ownership lost'); END''')
                row=self.store.db.execute('SELECT * FROM dat_workspace WHERE id=1').fetchone()
                if row is None:self.store.db.execute('INSERT INTO dat_workspace VALUES (1,?,?,NULL)',(binding,owner))
                elif row['binding']!=binding or row['owner']!=owner:raise ProtocolError('workspace ownership mismatch')
        except BaseException:self.store.close();raise

    def enqueue_local(self,action_id,now,ttl=300):
        if self.store.db.execute('SELECT 1 FROM dat_local_binding WHERE task=?',(action_id,)).fetchone(): raise ProtocolError('duplicate immutable local task')
        current=self.backlog()
        a={a['action_id']:a for a in current}.get(action_id)
        if a is None or a['state']!='READY' or next_action(current) is None: raise PermissionError('eligible local action required')
        # Require the selected highest-priority action; all local scope checks apply.
        if next_action(current)['action_id']!=action_id: raise PermissionError('not next authorized local action')
        if type(now) is not int or now<0 or type(ttl) is not int or not 1<=ttl<=300:raise ProtocolError('bounded local authority')
        digest=hashlib.sha256(canonical({k:v for k,v in a.items() if k not in ('state','evidence','next_executable_action')}).encode()).hexdigest()
        with self.store.tx():
            old=self.store.db.execute('SELECT * FROM dat_local_binding WHERE task=?',(action_id,)).fetchone()
            if old is not None:raise ProtocolError('duplicate local action: reconcile existing receipt, never reenqueue')
            self.store.db.execute('INSERT INTO dat_local_binding(task,action,digest) VALUES (?,?,?)',(action_id,action_id,digest))
            # Existing DDB task envelope/action allowlist unchanged. This is a fixture replay,
            # not a template granting source edits or financial execution.
            from dci.bridge.protocol import envelope
            m=envelope('TASK','brain','runner',action_id,'LOCAL_'+digest[:32],{'action':'fixture_replay','parameters':{}},self.store._next('brain','runner'),now,ttl)
            self.store._accept('brain',m,now)
        return m

    def claim(self,now):
        self.runner.recover(now)
        with self.store.tx():
            lock=self.store.db.execute('SELECT task FROM dat_workspace WHERE id=1').fetchone()['task']
            if lock is not None:return None  # uncertain/restarted claims retain ownership
            if self.store.db.execute("SELECT value FROM meta WHERE key='paused'").fetchone()[0]=='1':return None
            candidate=self.store.db.execute("SELECT t.id FROM tasks t JOIN dat_local_binding b ON b.task=t.id WHERE t.state='QUEUED' AND b.cancelled=0 AND b.revoked=0 ORDER BY t.rowid LIMIT 1").fetchone()
            if candidate is None:return None
            task_id=candidate['id']
            self.store.db.execute('UPDATE dat_workspace SET task=? WHERE id=1',(task_id,))
        # Upstream Runner owns leases/fences. Workspace is reserved before its claim.
        task=self.runner.claim(now)
        if task is None or task['id']!=task_id:raise ProtocolError('claim mismatch: retained for reconciliation')
        return task

    def finish(self,task,now,evidence):
        row=self.store.db.execute('SELECT * FROM dat_local_binding WHERE task=?',(task['id'],)).fetchone()
        if row is None or row['cancelled'] or row['revoked'] or self.store.db.execute("SELECT value FROM meta WHERE key='paused'").fetchone()[0]=='1':raise PermissionError('paused/cancelled/revoked local scope')
        expected={'task_id':task['id'],'correlation_id':task['correlation'],'scope_digest':row['digest'],'owner':self.owner}
        if type(evidence) is not dict or any(evidence.get(k)!=v for k,v in expected.items()) or evidence.get('passed') is not True:
            raise ProtocolError('completion/task/workspace correlation required')
        if type(evidence.get('implementation_commit')) is not str or len(evidence['implementation_commit'])!=40 or any(c not in '0123456789abcdef' for c in evidence['implementation_commit']):raise ProtocolError('exact implementation commit required')
        if type(evidence.get('tests')) is not list or not evidence['tests']:raise ProtocolError('actual test references required')
        self.runner.finish(task,now,evidence)
        with self.store.tx():self.store.db.execute('UPDATE dat_workspace SET task=NULL WHERE id=1 AND task=?',(task['id'],))
        return self.receipts()

    def cancel(self,task_id,now,*,revoke=False):
        identifier(task_id)
        with self.store.tx():
            row=self.store.db.execute('SELECT task FROM dat_local_binding WHERE task=?',(task_id,)).fetchone()
            if row is None:raise ProtocolError('unknown local action')
            column='revoked' if revoke else 'cancelled'
            self.store.db.execute('UPDATE dat_local_binding SET '+column+'=1 WHERE task=?',(task_id,))
            state=self.store.task(task_id)['state']
            if state=='RUNNING':self.runner._human(task_id,now,'CONTROL_PLANE_DEGRADED','Local development cancelled/revoked; reconcile side effects')
            elif state in ('QUEUED','RETRY_WAIT'):
                self.store.db.execute("UPDATE tasks SET state='REJECTED',lease=NULL WHERE id=?",(task_id,))
                self.store._status(task_id,'REJECTED','local scope cancelled/revoked',now)
            self.store.audit('runner','dat_local_revoke' if revoke else 'dat_local_cancel',{'task_id':task_id},now)

    def pause(self,now):
        with self.store.tx():
            self.store.db.execute("UPDATE meta SET value='1' WHERE key='paused'")
            self.store.audit('runner','dat_local_operator_pause',{},now)

    def receive_signed(self,key,packet,now):
        # Reuse existing HMAC verification; signature is not human approval.
        verify(key,packet,'controller_to_worker',now)
        raise PermissionError('DAT native task template/peer provisioning not certified; no external dispatch')

    def backlog(self):
        # Durable DDB results advance local planning; views never trigger execution.
        rows=json.loads(canonical(list(self.items.values())))
        for a in rows:
            row=self.store.db.execute('SELECT state,result FROM tasks WHERE id=?',(a['action_id'],)).fetchone()
            if row is None:continue
            if row['state']=='SUCCEEDED':
                ev=json.loads(row['result'])
                a['state']='COMPLETE';a['evidence']=['implementation:'+ev['implementation_commit']]+ev['tests']
            elif row['state']=='RUNNING':a['state']='RUNNING'
            elif row['state'] in ('NEEDS_HUMAN','FAILED','REJECTED','EXPIRED'):
                a['state']='BLOCKED'
        return rows

    def receipts(self):
        # Existing DDB RESULT envelopes are the durable receipts; JSONL is a view.
        return [m for m in self.store.status_messages('brain') if m['kind']=='RESULT']

    def close(self):self.store.close()

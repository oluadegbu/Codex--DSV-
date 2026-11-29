"""DCDL offline coordinator over PortfolioPlanner + signed DDB v1.

No native launcher, network loop, operational keys, credential enrollment or
activation API. Synthetic evidence can finish only this dedicated offline lab.
Markdown and STATUS observations are projections/wake hints, never authority.
"""
import hashlib
import json
from pathlib import Path
import os
import tempfile

from dci.bridge.protocol import ProtocolError, canonical
from .document_bridge import sha, integer, hexvalue, validate_document
from .planner import Job
from .windows_controller import AtomicPeerStore


REPOSITORY = 'oluadegbu/Codex--DSV-'
ROUTES = {
    'dmb-development': ('DMB', 'codex/dmb-ddb-v1', 'STATUS.md'),
    'dat-mt5-development': ('DAT_MT5', 'research/dat-mt5-edge-phase1',
                            'research/dat_mt5_edge/STATUS.md'),
}
# Fixed harmless synthetic templates only. No mailbox text becomes a prompt.
TEMPLATES = {
    'DMB-01': ('dmb-development', 'Reconcile owner and action scope',
               ('docs/master-program/',), 'DMB_QUEUE_SCOPE_OK'),
    'DAT_MT5-09': ('dat-mt5-development', 'Specify operator strategy contract',
                   ('research/dat_mt5_edge/',), 'MT5_OPERATOR_CONTRACT_OK'),
    'DAT_MT5-10': ('dat-mt5-development', 'Specify advisory and hard-risk boundary',
                   ('research/dat_mt5_edge/',), 'MT5_RISK_BOUNDARY_OK'),
}


def fixture_evidence(manifest):
    """Deterministic synthetic completion; never VERIFIED_NATIVE_CODEX."""
    action = manifest['action_id']
    artifact = {'simulation': True, 'action_id': action,
                'acceptance': TEMPLATES[action][3], 'task_id': sha(manifest)}
    return {'kind': 'VERIFIED_LOCAL_PAPER', 'scope_digest': sha(manifest),
            'result_digest': sha({'artifact': artifact, 'manifest': manifest}),
            'artifact_sha256': sha(artifact), 'git_commit': manifest['source_commit'],
            'audit_valid': True, 'exit_code': 0}


class DevelopmentLoop:
    """One bounded offline planning tick. Existing planner owns all job leases.

    Use separate DocumentNode stores/transports for each worker. The dedicated
    controller store is a PortfolioPlanner AtomicPeerStore, not an ordinary BHB
    Runner database. Master queue input is hash-pinned; no runtime migration.
    """
    def __init__(self, planner, queue, approved_queue_sha256, nodes,
                 controller_interval=300, worker_interval=420):
        if not isinstance(planner.store, AtomicPeerStore):
            raise PermissionError('Existing atomic portfolio authority required')
        if sha(queue) != approved_queue_sha256 or queue.get('dispatch_enabled') is not False:
            raise PermissionError('Pinned planning-only master queue required')
        integer(controller_interval, 300, 3600)
        integer(worker_interval, 420, 3600)
        if set(nodes) != set(ROUTES):
            raise PermissionError('Exact initial two-worker routes required')
        for worker, node in nodes.items():
            project = ROUTES[worker][0]
            if (node.role != 'supervisor' or node.policy.body['template'] != 'shadow_research'
                    or node.policy.body['worker_id'] != worker
                    or planner.workers.get(worker, {}).get('project_ids') != [project]):
                raise PermissionError('Offline DDB route/policy binding required')
        ids = [a['id'] for a in queue['actions']]
        if len(ids) != len(set(ids)):
            raise ProtocolError('Duplicate master action')
        self.queue = json.loads(canonical(queue))
        self.actions = {a['id']: a for a in self.queue['actions']}
        self.planner, self.store, self.nodes = planner, planner.store, nodes
        self.intervals = {'controller': controller_interval, 'worker': worker_interval}
        binding = sha({'queue': approved_queue_sha256, 'routes': ROUTES,
                       'policies': {w: n.policy.approved_sha256 for w, n in nodes.items()},
                       'cadence': self.intervals, 'mode': 'OFFLINE_SIMULATION'})
        with self.store.tx():
            old = self.store.db.execute("SELECT value FROM meta WHERE key='dcdl_binding'").fetchone()
            if old and old[0] != binding:
                raise PermissionError('DCDL drift requires reviewed migration')
            if not old:
                self.store.db.execute("INSERT INTO meta VALUES ('dcdl_binding',?)", (binding,))
                self.store.db.execute('CREATE TABLE dcdl_actions(action TEXT PRIMARY KEY, task TEXT UNIQUE, manifest TEXT, claim TEXT, source TEXT, state TEXT)')
                self.store.db.execute('CREATE TABLE dcdl_reports(digest TEXT PRIMARY KEY, task TEXT UNIQUE, body TEXT)')
                self.store.db.execute('CREATE TABLE dcdl_status(worker TEXT PRIMARY KEY, head TEXT, digest TEXT)')
                self.store.db.execute('CREATE TABLE dcdl_ticks(name TEXT PRIMARY KEY, at INTEGER)')
                self.store.db.execute('CREATE TABLE dcdl_notices(id TEXT PRIMARY KEY, category TEXT, state TEXT, attempts INTEGER DEFAULT 0)')
                self.store.audit('dcdl', 'offline_bound', {'binding': binding}, 1)

    def _guard(self):
        self.store.verify_audit()
        if self.store.db.execute("SELECT 1 FROM meta WHERE key='dcdl_revoked'").fetchone():
            raise PermissionError('Standing authority revoked; new dispatch disabled')
        if self.store.db.execute("SELECT value FROM meta WHERE key='paused'").fetchone()[0] == '1':
            raise PermissionError('Operator PAUSE/STOP; new dispatch disabled')

    def revoke(self, now):
        """Local trusted control only; never interpret a mailbox reply as approval."""
        with self.store.tx():
            self.store.verify_audit()
            self.store.db.execute("INSERT OR IGNORE INTO meta VALUES ('dcdl_revoked','1')")
            self.store.audit('operator-local', 'dcdl_revoked', {'new_dispatch': False}, now)

    def pause(self, now):
        with self.store.tx():
            self.store.verify_audit()
            self.store.db.execute("UPDATE meta SET value='1' WHERE key='paused'")
            self.store.audit('operator-local', 'dcdl_paused', {'drain_only': True}, now)

    def due(self, name, now, event=False):
        """Events wake a bounded tick only; duplicate events cannot grant work."""
        integer(now, 1, 2**53)
        role = name.split(':', 1)[0]
        if (role not in self.intervals or (role == 'controller' and name != 'controller')
                or (role == 'worker' and name[7:] not in ROUTES)):
            raise PermissionError('Unknown cadence route')
        with self.store.tx():
            self.store.verify_audit()
            row = self.store.db.execute('SELECT at FROM dcdl_ticks WHERE name=?', (name,)).fetchone()
            if row and now < row[0]: raise PermissionError('Clock rollback')
            if row and (now == row[0] or (not event and now-row[0] < self.intervals[role])):
                return False
            self.store.db.execute('INSERT INTO dcdl_ticks VALUES (?,?) ON CONFLICT(name) DO UPDATE SET at=excluded.at', (name, now))
            return True

    def observe_status(self, worker, commit, raw):
        """GitHub connector supplies exact commit bytes. Hint cannot finish a task."""
        if worker not in ROUTES or type(raw) is not str or len(raw.encode()) > 65536:
            raise PermissionError('Bounded known status route required')
        hexvalue(commit, 40)
        digest = hashlib.sha256(raw.encode()).hexdigest()
        with self.store.tx():
            self.store.verify_audit()
            old = self.store.db.execute('SELECT head,digest FROM dcdl_status WHERE worker=?', (worker,)).fetchone()
            if old and old['head'] == commit and old['digest'] != digest:
                raise PermissionError('Exact-commit status substitution')
            if old and (old['head'], old['digest']) == (commit, digest): return False
            self.store.db.execute('INSERT INTO dcdl_status VALUES (?,?,?) ON CONFLICT(worker) DO UPDATE SET head=excluded.head,digest=excluded.digest', (worker, commit, digest))
        return True

    def eligible(self, worker):
        completed = {r[0] for r in self.store.db.execute("SELECT action FROM dcdl_actions WHERE state='COMPLETE'")}
        candidates = []
        for action, spec in self.actions.items():
            if action not in TEMPLATES or TEMPLATES[action][0] != worker: continue
            if spec['state'] != 'READY_OFFLINE' or spec['approval_category'] != 'EXISTING_OFFLINE': continue
            if spec['project'] != ROUTES[worker][0]: raise PermissionError('Cross-project action binding')
            if any(dep not in completed for dep in spec['dependencies']): continue
            if self.store.db.execute('SELECT 1 FROM dcdl_actions WHERE action=?', (action,)).fetchone(): continue
            candidates.append(spec)
        return sorted(candidates, key=lambda a: (a['priority'], a['id']))

    def seed(self, worker, source_report, now):
        """Bind every task field through SHA256(manifest) as signed task_id."""
        self._guard()
        if worker not in self.nodes: raise PermissionError('Unknown worker')
        n = self.nodes[worker]
        n.require_open()
        validate_document(source_report, n.policy, now)
        if (source_report['role'] != 'worker' or source_report['kind'] != 'REPORT'
                or source_report['body']['status'] not in ('IDLE', 'SUCCEEDED')
                or now-source_report['issued_at'] > n.policy.body['report_max_age']):
            raise PermissionError('Fresh authenticated worker source required')
        seen = n.store.db.execute('SELECT digest FROM ddb_seen WHERE role=? AND seq=?',
                                  ('worker', source_report['sequence'])).fetchone()
        if seen is None or seen[0] != sha(source_report):
            raise PermissionError('Source must be consumed from verified DDB stream')
        options = self.eligible(worker)
        if not options: return None
        spec = options[0]
        if len(list(self.store.db.execute('SELECT 1 FROM dcdl_actions WHERE json_extract(manifest,\'$.worker_id\')=?', (worker,)))) >= n.policy.body['max_tasks']:
            return None
        w = self.planner.workers[worker]
        status = self.store.db.execute('SELECT * FROM dcdl_status WHERE worker=?', (worker,)).fetchone()
        if not status: raise PermissionError('Exact published status reference required')
        manifest = {'version': 1, 'mode': 'OFFLINE_SIMULATION', 'action_id': spec['id'],
                    'project': spec['project'], 'worker_id': worker, 'repository': REPOSITORY,
                    'branch': ROUTES[worker][1], 'workspace': w['workspace'],
                    'objective': TEMPLATES[spec['id']][1], 'permitted_paths': list(TEMPLATES[spec['id']][2]),
                    'dependencies': spec['dependencies'], 'acceptance': spec['acceptance'],
                    'approval': 'EXISTING_OFFLINE', 'source_commit': w['expected_commit'],
                    'status_commit': status['head'], 'status_sha256': status['digest'],
                    'source_report': sha(source_report), 'policy_sha256': n.policy.approved_sha256,
                    'limits': {k: w[k] for k in ('max_seconds', 'memory_mb', 'cpu_seconds', 'max_output_bytes')},
                    'expires': min(now+600, n.policy.body['expires'])}
        task = sha(manifest)
        # Existing planner validates workspace, dependency, priority and budgets.
        with self.store.tx():
            self._guard()
            self.planner.submit(Job(task, task, spec['project'], priority=100-int(spec['priority'][1:]),
                                    ttl_seconds=manifest['expires']-now), now)
            self.store.db.execute('INSERT INTO dcdl_actions VALUES (?,?,?,NULL,?,?)',
                (spec['id'], task, canonical(manifest), canonical(source_report), 'QUEUED'))
            # Conservative serialization for all publication in the same repo.
            # Independent computation can run concurrently; these known worker
            # branches/paths are disjoint. Any shared paths add a common lock.
            resources = ['workspace:'+w['workspace'], 'branch:'+ROUTES[worker][1]]
            self.store.db.execute('UPDATE master_jobs SET resources=? WHERE task=?', (canonical(resources), task))
        return manifest

    def dispatch(self, now):
        self._guard()
        # Hold the controller transaction through enqueue into durable per-route
        # outboxes. Publication is separate, bounded and reconciled by DDB flush.
        sent = []
        with self.store.tx():
            self._guard()
            for claim in self.planner.claim(now):
                row = self.store.db.execute('SELECT * FROM dcdl_actions WHERE task=?', (claim['id'],)).fetchone()
                if row is None: raise PermissionError('Unbound planner job')
                manifest = json.loads(row['manifest'])
                n = self.nodes[manifest['worker_id']]
                try:
                    n.require_open(); n.policy.check(now)
                    source = json.loads(row['source'])
                    validate_document(source, n.policy, now)
                    if now-source['issued_at'] > n.policy.body['report_max_age']:
                        raise PermissionError('Source heartbeat/report expired')
                except PermissionError:
                    self.planner.finish(claim, {'task_id': claim['id'],
                        'scope_digest': claim['scope_digest'], 'workspace': claim['workspace'],
                        'worker_id': claim['worker'], 'outcome': 'BEFORE_START_UNAVAILABLE'}, now)
                    self.exception('MISSING_AUTHORIZATION', manifest['worker_id'], now)
                    continue
                body = {'directive_id': 'dcdl-'+claim['id'][:32], 'task_id': claim['id'],
                        'correlation_id': claim['id'], 'template': 'shadow_research',
                        'source_report': manifest['source_report']}
                # Repeating a controller crash window returns the same DDB doc;
                # it cannot mint another task identity or execute anything here.
                doc = n.enqueue('DIRECTIVE', body, 'directive-'+claim['id'][:32], now)
                self.store.db.execute("UPDATE dcdl_actions SET claim=?,state='DISPATCHED' WHERE task=?", (canonical(claim), claim['id']))
                self.store.audit('dcdl', 'signed_offline_dispatch', {'task': claim['id'], 'manifest_sha256': sha(manifest)}, now)
                sent.append((manifest, doc))
        return sent

    def cancel(self, task, now):
        """No remote kill claim: queued work cancels; dispatched work quarantines."""
        with self.store.tx():
            self.store.verify_audit()
            row = self.store.db.execute('SELECT * FROM dcdl_actions WHERE task=?', (task,)).fetchone()
            if row is None: raise PermissionError('Unknown task')
            if row['state'] in {'COMPLETE', 'CANCELLED', 'QUARANTINED'}: return
            if row['state'] == 'QUEUED':
                self.store.db.execute("UPDATE tasks SET state='REJECTED' WHERE id=?", (task,))
                state = 'CANCELLED'
            else:
                from dci.bridge.runner import Runner
                Runner(self.store, self.planner.workspace)._human(task, now,
                    'CONTROL_PLANE_DEGRADED', 'Cancellation requested; actual execution/termination unconfirmed')
                state = 'QUARANTINED'
                self.exception('EXECUTION_UNCERTAIN', task, now)
            self.store.db.execute('UPDATE dcdl_actions SET state=? WHERE task=?', (state, task))
            self.store.audit('dcdl', 'cancellation_requested', {'task': task, 'state': state,
                              'termination_acknowledged': False}, now)

    def accept(self, worker, doc, now):
        """Called only by DocumentNode.consume after stream validation."""
        if worker not in self.nodes: raise PermissionError('Wrong worker route')
        n = self.nodes[worker]
        validate_document(doc, n.policy, now)
        if doc['role'] != 'worker' or doc['kind'] != 'REPORT': return
        b = doc['body']
        if b['status'] == 'IDLE': return
        digest = sha(doc)
        with self.store.tx():
            self.store.verify_audit()
            old = self.store.db.execute('SELECT digest FROM dcdl_reports WHERE task=?', (b['task_id'],)).fetchone()
            if old:
                if old[0] != digest: raise PermissionError('Conflicting completion replay')
                # The controller and role outbox are separate durable stores.
                # Reconcile a crash after controller commit but before the
                # consume transaction commits its COMPLETE outbox/seen fence.
                n.enqueue('COMPLETE', {'directive_id': b['directive_id'], 'report_digest': digest,
                    'verdict': 'ACCEPT_ATTESTED_SHADOW'}, 'complete-'+b['task_id'][:32], now)
                return
            row = self.store.db.execute('SELECT * FROM dcdl_actions WHERE task=?', (b['task_id'],)).fetchone()
            if row is None or row['state'] != 'DISPATCHED': raise PermissionError('Unsolicited completion')
            manifest, claim = json.loads(row['manifest']), json.loads(row['claim'])
            if manifest['worker_id'] != worker or b['directive_id'] != 'dcdl-'+b['task_id'][:32]:
                raise PermissionError('Completion route mismatch')
            base = {'task_id': claim['id'], 'scope_digest': claim['scope_digest'],
                    'workspace': claim['workspace'], 'worker_id': worker}
            if b['status'] == 'NEEDS_HUMAN':
                self.planner.finish(claim, {**base, 'outcome': 'AMBIGUOUS'}, now)
                self.store.db.execute("UPDATE dcdl_actions SET state='QUARANTINED' WHERE task=?", (b['task_id'],))
                self.exception('EXECUTION_UNCERTAIN', b['task_id'], now)
                return
            if now-doc['issued_at'] > n.policy.body['report_max_age'] or b['evidence'] != fixture_evidence(manifest):
                raise PermissionError('Unverified/stale/substituted synthetic completion')
            self.planner.finish(claim, {**base, 'outcome': 'COMPLETE', 'passed': True,
                                       'simulation': True, 'signed_report': digest}, now)
            n.enqueue('COMPLETE', {'directive_id': b['directive_id'], 'report_digest': digest,
                                   'verdict': 'ACCEPT_ATTESTED_SHADOW'}, 'complete-'+b['task_id'][:32], now)
            self.store.db.execute('INSERT INTO dcdl_reports VALUES (?,?,?)', (digest, b['task_id'], canonical(doc)))
            self.store.db.execute("UPDATE dcdl_actions SET state='COMPLETE' WHERE task=?", (b['task_id'],))
            self.store.audit('dcdl', 'synthetic_completion_verified', {'task': b['task_id'], 'digest': digest}, now)

    def exception(self, category, scope, now):
        if category not in {'MISSING_AUTHORIZATION', 'SECURITY_INTEGRITY', 'EXECUTION_UNCERTAIN',
                            'INFRASTRUCTURE_FAILURE', 'SPENDING', 'ARCHITECTURE',
                            'PRODUCTION_CHANGE', 'FINANCIAL_AUTHORITY'}:
            raise PermissionError('Routine work must not escalate')
        key = sha({'category': category, 'scope': scope})
        with self.store.tx():
            self.store.verify_audit()
            fresh = self.store.db.execute('INSERT OR IGNORE INTO dcdl_notices(id,category,state) VALUES (?,?,?)',
                (key, category, 'DELIVERY_DISABLED')).rowcount
            if fresh: self.store.audit('dcdl', 'exception_queued', {'id': key, 'category': category, 'approval': False}, now)
        return key

    def projection(self):
        """Human-readable views only; cannot be fed back as execution input."""
        self.store.verify_audit()
        return {'simulation': True, 'native_dispatch_enabled': False,
                'actions': [dict(r) for r in self.store.db.execute('SELECT action,task,state FROM dcdl_actions ORDER BY rowid')],
                'exceptions': [dict(r) for r in self.store.db.execute('SELECT * FROM dcdl_notices ORDER BY id')],
                'fallback_seconds': self.intervals}

    def export_mailboxes(self, destination, now):
        """Publish a complete NEW local projection snapshot, never trusted input.

        Destination is operator-selected local scratch, not a mailbox value.
        Existing snapshots are never overwritten; no GitHub publication here.
        """
        destination = Path(destination)
        if destination.exists() or destination.is_symlink() or not destination.parent.is_dir():
            raise PermissionError('Fresh projection destination in existing scratch required')
        self.store.verify_audit()
        files = {'STANDING_AUTHORITY.md': '# Standing authority\n\nOffline development only. Markdown grants no authority. Native workers, trust enrollment, persistent scheduling, production and trading are disabled. Revocation/PAUSE stops new dispatch.\n',
                 'HUMAN_APPROVAL_QUEUE.md': '# Human exception queue\n\nNotification delivery disabled; no approval inferred.\n\n'+
                    '\n'.join(f"- {r['id']}: {r['category']} ({r['state']})" for r in self.store.db.execute('SELECT * FROM dcdl_notices ORDER BY id'))+'\n',
                 'MASTER_ACTION_QUEUE.json': canonical({'baseline': self.queue,
                     'offline_projection': self.projection(), 'real_actions_completed_by_simulation': False})+'\n'}
        for worker in ROUTES:
            rows = self.store.db.execute("SELECT * FROM dcdl_actions WHERE json_extract(manifest,'$.worker_id')=? ORDER BY rowid", (worker,)).fetchall()
            files[worker+'/TASK.md'] = '# Task projection — NOT EXECUTABLE AUTHORITY\n\n'+('\n\n'.join('```json\n'+r['manifest']+'\n```' for r in rows) or 'No assigned offline fixture.')+'\n'
            files[worker+'/STATUS.md'] = '# Worker projection\n\nOFFLINE_SIMULATION; native identity/execution NOT CERTIFIED.\n\n'+'\n'.join(f"- {r['action']}: {r['state']} ({r['task']})" for r in rows)+'\n'
            files[worker+'/HEARTBEAT.json'] = canonical({'mode': 'OFFLINE_SIMULATION', 'worker': worker,
                'projection_at': now, 'live_worker_verified': False, 'fallback_seconds': self.intervals['worker']})+'\n'
            reports = self.store.db.execute("SELECT r.body FROM dcdl_reports r JOIN dcdl_actions a ON a.task=r.task WHERE json_extract(a.manifest,'$.worker_id')=? ORDER BY r.rowid", (worker,)).fetchall()
            files[worker+'/TASK_RECEIPTS.jsonl'] = ''.join(r[0]+'\n' for r in reports)
        temporary = Path(tempfile.mkdtemp(prefix='.dcdl-projection-', dir=destination.parent))
        # No Markdown is ever added to the strict documents-only DDB carrier.
        for relative, value in files.items():
            path = temporary/relative
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('x', encoding='utf-8', newline='\n') as stream:
                stream.write(value); stream.flush(); os.fsync(stream.fileno())
        # Existing supported foreground lock serializes cooperative publishers.
        # This is logical single-writer ownership, not hostile-UID confinement.
        from .document_cli import exclusive
        with exclusive(destination.parent/'.dcdl-projection.lock'):
            if destination.exists() or destination.is_symlink():
                raise PermissionError('Projection already published; temp retained')
            os.rename(temporary, destination)
        return {relative: hashlib.sha256(value.encode()).hexdigest() for relative, value in files.items()}


class FixtureMailboxBackend:
    """Tests only; fixed pure outputs. Reject real/native manifest modes."""
    def __init__(self, node, manifests):
        self.node, self.manifests = node, json.loads(canonical(manifests))
        with node.store.tx():
            node.store.db.execute('CREATE TABLE IF NOT EXISTS dcdl_fixture_runs(task TEXT PRIMARY KEY, evidence TEXT)')

    def run(self, directive, now):
        self.node.require_open(); self.node.policy.check(now)
        manifest = self.manifests.get(directive['task_id'])
        if (manifest is None or sha(manifest) != directive['task_id']
                or manifest['mode'] != 'OFFLINE_SIMULATION'
                or manifest['worker_id'] != self.node.policy.body['worker_id']
                or directive['source_report'] != manifest['source_report']
                or manifest['policy_sha256'] != self.node.policy.approved_sha256
                or now >= manifest['expires']):
            raise PermissionError('Exact offline manifest binding required')
        with self.node.store.tx():
            self.node.store.verify_audit()
            old = self.node.store.db.execute('SELECT evidence FROM dcdl_fixture_runs WHERE task=?', (directive['task_id'],)).fetchone()
            if old: return json.loads(old[0])
            evidence = fixture_evidence(manifest)
            self.node.store.db.execute('INSERT INTO dcdl_fixture_runs VALUES (?,?)', (directive['task_id'], canonical(evidence)))
            self.node.store.audit('dcdl-fixture', 'synthetic_effort', {'task': directive['task_id'], 'simulation': True}, now)
            return evidence

    def review(self, report, now):
        row = self.node.store.db.execute('SELECT evidence FROM dcdl_fixture_runs WHERE task=?', (report['task_id'],)).fetchone()
        if row is None or json.loads(row[0]) != report['evidence']:
            raise PermissionError('No exact sealed synthetic fixture evidence')

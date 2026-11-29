"""Local planning metadata. A queue entry never grants financial or remote authority."""
from copy import deepcopy
from dci.bridge.protocol import ProtocolError, canonical, identifier

STATES={'READY','RUNNING','COMPLETE','BLOCKED','NEEDS_HUMAN','QUEUED'}
FIELDS={'action_id','objective','priority','dependencies','state','authorized_scope',
        'acceptance_criteria','evidence_requirements','approval_classification',
        'estimated_effort','next_executable_action','evidence'}
OFFLINE_SCOPES={'SOURCE_REVIEW','OFFLINE_IMPLEMENTATION','SYNTHETIC_TESTS','DOCUMENTATION'}


def validate_queue(items,previous=None):
    if type(items) is not list or not 1<=len(items)<=100: raise ProtocolError('bounded backlog required')
    rows={}
    for a in items:
        if type(a) is not dict or set(a)!=FIELDS: raise ProtocolError('action schema')
        identifier(a['action_id'])
        if a['action_id'] in rows: raise ProtocolError('duplicate immutable action ID')
        if a['priority'] not in ('P0','P1','P2') or a['state'] not in STATES: raise ProtocolError('priority/state')
        for k in ('objective','estimated_effort','next_executable_action','approval_classification'):
            if type(a[k]) is not str or not 1<=len(a[k])<=2048: raise ProtocolError('bounded action text')
        for k in ('dependencies','authorized_scope','acceptance_criteria','evidence_requirements','evidence'):
            if type(a[k]) is not list or len(a[k])>32 or any(type(x) is not str or not 1<=len(x)<=512 for x in a[k]): raise ProtocolError('bounded action list')
        if not a['acceptance_criteria'] or not a['evidence_requirements'] or not a['authorized_scope']: raise ProtocolError('scope/criteria/evidence required')
        if len(set(a['dependencies']))!=len(a['dependencies']) or a['action_id'] in a['dependencies']: raise ProtocolError('dependency identity')
        if a['state']=='COMPLETE' and not a['evidence']: raise ProtocolError('completion evidence required')
        rows[a['action_id']]=a
    visited=set()
    def visit(key,chain):
        if key not in rows or key in chain: raise ProtocolError('missing or cyclic dependency')
        if key in visited:return
        for dep in rows[key]['dependencies']:visit(dep,chain|{key})
        visited.add(key)
    for key,a in rows.items():
        visit(key,set())
        if a['state']=='COMPLETE' and any(rows[d]['state']!='COMPLETE' for d in a['dependencies']): raise ProtocolError('completed dependency missing')
    if previous is not None:
        prior=validate_queue(previous)
        if not set(prior)<=set(rows): raise ProtocolError('immutable action IDs cannot disappear')
        for key,old in prior.items():
            stable=lambda x:{k:v for k,v in x.items() if k not in ('state','evidence','next_executable_action')}
            if stable(old)!=stable(rows[key]): raise ProtocolError('action scope mutated; allocate a new ID')
            if old['state']=='COMPLETE' and rows[key]['state']!='COMPLETE': raise ProtocolError('completed action cannot be repeated')
    return rows


def next_action(items):
    rows=validate_queue(items)
    eligible=[a for a in rows.values() if a['state']=='READY' and a['approval_classification']=='AUTHORIZED_LOCAL_OFFLINE'
              and set(a['authorized_scope'])<=OFFLINE_SCOPES and all(rows[d]['state']=='COMPLETE' for d in a['dependencies'])]
    return deepcopy(min(eligible,key=lambda a:(a['priority'],a['action_id']))) if eligible else None

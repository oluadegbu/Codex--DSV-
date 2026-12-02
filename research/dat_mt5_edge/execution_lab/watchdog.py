"""Independent evaluator/ledger in the offline model, not a deployed OS watchdog."""
from dataclasses import dataclass,asdict
import hashlib
from phase7.simulator import Ledger,Blocked,Policy,canonical

@dataclass(frozen=True)
class Health:
    sequence:int
    timestamp_ms:int
    quote_ms:int
    heartbeat_ms:int
    reconciled_ms:int
    approval_expires_ms:int
    account:str='FIXTURE-DEMO-001'
    server:str='OFFLINE-FIXTURE-SERVER'
    connected:bool=True
    journal_ok:bool=True
    cancel_uncertain:bool=False
    snapshot_complete:bool=True
    position_ids:tuple=()
    pending_ids:tuple=()
    foreign_ids:tuple=()


def health_problems(h,now):
    if type(h) is not Health or type(now) is not int or now<0:raise Blocked('health type/clock')
    if type(h.sequence) is not int or h.sequence<1:raise Blocked('health sequence')
    if (h.account,h.server)!=(Policy().identity.account,Policy().identity.server):raise Blocked('identity mismatch')
    for flag in (h.connected,h.journal_ok,h.cancel_uncertain,h.snapshot_complete):
        if type(flag) is not bool:raise Blocked('health flags')
    for xs in (h.position_ids,h.pending_ids,h.foreign_ids):
        if type(xs) is not tuple or len(xs)>100 or len(set(xs))!=len(xs) or any(type(x) is not str or not 1<=len(x)<=64 for x in xs):raise Blocked('snapshot ids')
    issues=[]
    for name,at in [('SNAPSHOT',h.timestamp_ms),('QUOTE',h.quote_ms),('HEARTBEAT',h.heartbeat_ms),('RECONCILIATION',h.reconciled_ms)]:
        if type(at) is not int or not 0<=now-at<=5000:issues.append(name+'_STALE_OR_FUTURE')
    if type(h.approval_expires_ms) is not int or h.approval_expires_ms<=now:issues.append('SCOPE_EXPIRED')
    if not h.connected:issues.append('DISCONNECTED')
    if not h.journal_ok:issues.append('JOURNAL_INVALID')
    if h.cancel_uncertain:issues.append('CANCELLATION_UNCERTAIN')
    if not h.snapshot_complete:issues.append('INCOMPLETE_ACCOUNT_SNAPSHOT')
    if h.foreign_ids:issues.append('FOREIGN_EXPOSURE')
    if len(h.position_ids)+len(h.pending_ids)>Policy().max_positions:issues.append('HARD_POSITION_RESERVATION_CAP')
    return issues

class Watchdog:
    def __init__(self,path,*,initialize=False):
        self.store=Ledger(path,{'role':'OFFLINE_INDEPENDENT_WATCHDOG','identity':asdict(Policy().identity)},initialize)
        if self.store.was_new:
            with self.store.db:self.store.put('state',{'halted':False,'last_now':-1,'sample_ms':-1,'sequence':0,'digest':None,'zero':None,'reason':[]})
        self.store.require(('state',))

    def sample(self,h,now):
        s=self.store.get('state')
        try:
            issues=health_problems(h,now)
            if now<s['last_now'] or h.timestamp_ms<s['sample_ms']:raise Blocked('watchdog clock/snapshot regressed')
            digest=hashlib.sha256(canonical(asdict(h)).encode()).hexdigest()
            if h.sequence<=s['sequence']:
                if h.sequence!=s['sequence'] or digest!=s['digest']:raise Blocked('health replay conflict')
                # Replays cannot renew freshness or bypass expiry/disconnect checks.
                if issues:
                    with self.store.db:
                        s['halted']=True;s['reason']=issues;s['zero']=None;s['last_now']=now
                        self.store.put('state',s);self.store.event('WATCHDOG_REPLAY_EXPIRED',s)
                return self._result(s,False,issues+['REPLAY_NOT_NEW_FLAT_EVIDENCE'])
            if s['sequence'] and h.sequence!=s['sequence']+1:issues.append('SNAPSHOT_SEQUENCE_GAP')
        except (ValueError,TypeError):
            with self.store.db:s['halted']=True;s['reason']=['INVALID_HEALTH_EVIDENCE'];s['zero']=None;self.store.put('state',s);self.store.event('WATCHDOG_HALTED',s)
            raise
        flat=not issues and not h.position_ids and not h.pending_ids and not h.foreign_ids
        proven=bool(flat and s['zero'] is not None and 1000<=h.timestamp_ms-s['zero']<=5000)
        if issues:s['halted']=True;s['reason']=issues;s['zero']=None
        elif flat:s['zero']=h.timestamp_ms if s['zero'] is None or h.timestamp_ms-s['zero']>5000 else s['zero']
        else:s['zero']=None
        s.update(last_now=now,sample_ms=h.timestamp_ms,sequence=h.sequence,digest=digest)
        with self.store.db:self.store.put('state',s);self.store.event('WATCHDOG_EVIDENCE_SAMPLE',{'health':asdict(h),'state':s,'flat_model':proven})
        return self._result(s,proven,issues)

    def _result(self,s,flat,issues):
        return {'scope':'OFFLINE_WATCHDOG_MODEL','halted':s['halted'],'action':'HALT_REQUEST_OWNED_REDUCTION_REVIEW' if s['halted'] else 'OBSERVE_ONLY',
                'issues':issues,'two_sample_flat_evidence_in_fixture_model':flat,'broker_flat_verified':False,
                'execution_authority':False,'native_watchdog_deployed':False}
    def close(self):self.store.close()

"""Mutation-free safety evidence facade. Only its own/watchdog lab journals change.

No order method, transport, credential, native task or financial authority exists.
Cross-ledger fences detect cooperative changes, not privileged tampering/ABA.
"""
from dataclasses import dataclass,asdict
from decimal import Decimal
import hashlib
from phase7.simulator import Ledger,Blocked,Policy,canonical
from phase6_2.readiness import positive,nonnegative,decimal
from execution_lab.cancellation import CancelReview
from execution_lab.inventory import Inventory
from operator_strategy.fill_replay import FillReplay
from execution_lab.watchdog import Watchdog,Health
from execution_lab.economics import Spec,margin,margin_budget
from operator_strategy.snapshots import Snapshot,reconcile_snapshot

@dataclass(frozen=True)
class Scope:
    digest:str
    owner:str
    start_ms:int
    expires_ms:int
    mode:str='OFFLINE_FIXTURE'

    def validate(self,now):
        for h in (self.digest,self.owner):
            if type(h) is not str or len(h)!=64 or any(c not in '0123456789abcdef' for c in h):raise Blocked('scope/owner digest')
        if self.mode!='OFFLINE_FIXTURE' or any(type(x) is not int for x in (now,self.start_ms,self.expires_ms)) or not 0<=self.start_ms<=now<self.expires_ms or not 0<self.expires_ms-self.start_ms<=300000:raise Blocked('bounded local fixture scope only')

@dataclass(frozen=True)
class Frame:
    sequence:int
    timestamp_ms:int
    scope_digest:str
    owner:str
    source_heads:tuple
    bid:str
    ask:str
    equity:str
    external_used_margin:str
    other_reserves:str
    fx:tuple
    heartbeat_ms:int
    connected:bool=True
    snapshot_complete:bool=True
    position_snapshot:Snapshot|None=None

class SafetyFacade:
    def __init__(self,path,scope,cancel,inventory,replay,watchdog,*,initialize=False):
        if type(scope) is not Scope:raise Blocked('typed local scope required')
        scope.validate(scope.start_ms)
        if type(cancel) is not CancelReview or type(inventory) is not Inventory or type(replay) is not FillReplay or type(watchdog) is not Watchdog:raise Blocked('fixed offline model types')
        if cancel.replay is not replay or replay.owner_digest!=scope.owner or inventory.owners!=(scope.owner,):raise Blocked('original single-owner/source binding')
        if (replay.intent['account'],replay.intent['server'])!=(Policy().identity.account,Policy().identity.server):raise Blocked('fixture account identity')
        if inventory.spec!=Spec():raise Blocked('position/risk contract conversion requires separate reviewed binding')
        self.scope,self.cancel,self.inventory,self.replay,self.watchdog=scope,cancel,inventory,replay,watchdog
        self.store=Ledger(path,{'role':'OFFLINE_UNIFIED_SAFETY','scope':asdict(scope),'intent':replay.intent,'inventory_mode':inventory.mode},initialize)
        if self.store.was_new:
            with self.store.db:self.store.put('state',{'sequence':0,'last_now':-1,'digest':None,'result':None,'halted':False,'uncertain':False,'pending':None})
        self.store.require(('state',))
        if self.store.get('state')['pending'] is not None:self._halt('INTERRUPTED_EVIDENCE_CYCLE',uncertain=True)

    def heads(self):return tuple(x.store.verify() for x in (self.cancel,self.inventory,self.replay))

    def _halt(self,reason,uncertain=False):
        with self.store.db:
            s=self.store.get('state');s['halted']=True;s['uncertain']=s['uncertain'] or uncertain;s['pending']=None
            self.store.put('state',s);self.store.event('UNIFIED_EVIDENCE_HALTED',{'reason':reason,'uncertain':uncertain})

    def evaluate(self,f,now):
        try:return self._evaluate(f,now)
        except Exception:
            self._halt('INVALID_OR_INTERRUPTED_EVIDENCE',uncertain=self.store.get('state')['pending'] is not None)
            raise

    def _evaluate(self,f,now):
        self.scope.validate(now);s=self.store.get('state')
        if s['uncertain']:raise Blocked('uncertain cycle retained; no blind retry')
        if type(f) is not Frame or type(f.sequence) is not int or f.sequence<1 or type(f.timestamp_ms) is not int or not 0<=now-f.timestamp_ms<=5000 or now<s['last_now']:raise Blocked('frame clock/sequence')
        if f.scope_digest!=self.scope.digest or f.owner!=self.scope.owner or type(f.connected) is not bool or type(f.snapshot_complete) is not bool:raise Blocked('scope/owner/flags')
        if type(f.source_heads) is not tuple or f.source_heads!=self.heads():raise Blocked('mixed or changed source journals')
        fingerprint=hashlib.sha256(canonical(asdict(f)).encode()).hexdigest()
        if f.sequence<=s['sequence']:
            if f.sequence!=s['sequence'] or fingerprint!=s['digest']:raise Blocked('frame replay conflict')
            with self.store.db:
                s['last_now']=now;self.store.put('state',s)
                self.store.event('UNIFIED_REPLAY_OBSERVED',{'sequence':f.sequence,'now':now})
            return {**s['result'],'fresh_evidence':False,'fixture_flat_evidence':False,'halted':s['halted']}
        if f.sequence!=s['sequence']+1:raise Blocked('frame gap requires reconciliation')
        b,a=positive(f.bid),positive(f.ask)
        spec=self.inventory.spec
        if b>a or b%positive(spec.tick_size) or a%positive(spec.tick_size):raise Blocked('quote/grid')
        with self.store.db:
            s['pending']=fingerprint;self.store.put('state',s)
            self.store.event('EVIDENCE_INTENT_BEFORE_WATCHDOG',{'sequence':f.sequence,'frame_digest':fingerprint})
        cv=self.cancel.view();iv=self.inventory.view(f.bid,f.ask,f.fx,now)
        events=tuple(self.replay.store.get('events'));rv=self.replay.store.get('view')
        issues=list(iv['issues'])
        if cv['unresolved']:issues.append('CANCELLATION_OR_ORDER_UNRESOLVED')
        if cv['quarantined']:issues.append('CANCEL_QUARANTINE')
        if not f.connected:issues.append('DISCONNECTED')
        if not f.snapshot_complete:issues.append('ACCOUNT_SNAPSHOT_INCOMPLETE')
        positions=tuple(iv['positions'].values())
        if any(p['owner']!=self.scope.owner for p in positions):raise Blocked('foreign inventory owner')
        if f.position_snapshot is not None:
            ps=f.position_snapshot
            if type(ps) is not Snapshot or ps.sequence!=f.sequence or ps.timestamp_ms!=f.timestamp_ms or (decimal(ps.bid),decimal(ps.ask))!=(b,a):raise Blocked('position/frame correlation')
            pr=reconcile_snapshot(self.replay.intent,events,ps,self.scope.owner,now,max_risk=Policy().risk_per_trade)
            book={(p['position_id'],p['owner'],p['side'],decimal(p['lots']),decimal(p['entry'])) for p in positions}
            observed={(p.position_id,p.owner_digest,p.side,decimal(p.lots),decimal(p.entry)) for p in ps.positions}
            if book!=observed:raise Blocked('order/deal/position and inventory mismatch')
            issues+=pr['problems']
            flat_link=pr['flat_evidence_in_fixture_model'];linkage_valid=True
        else:
            flat_link=not positions and decimal(cv['observed_fill_lots'])==0;linkage_valid=flat_link
            if positions or decimal(cv['observed_fill_lots']):issues.append('FRESH_ORDER_DEAL_POSITION_LINKAGE_REQUIRED')
        pending=decimal(rv['unresolved_lots'])
        pending_margin=margin(spec,str(pending),f.ask,'USD',f.fx,now) if pending else Decimal(0)
        if iv['gross_margin_reserve'] is None:issues.append('MARGIN_UNQUANTIFIED');budget=None
        else:
            budget=margin_budget(str(decimal(iv['gross_margin_reserve'])+pending_margin),f.equity,f.external_used_margin,f.other_reserves)
            if not budget['fixture_budget_sufficient']:issues.append('MARGIN_BUDGET_INSUFFICIENT')
        # Source ledgers are sampled independently; recheck after all model reads.
        if self.heads()!=f.source_heads:raise Blocked('source changed during evidence evaluation')
        health=Health(f.sequence,f.timestamp_ms,f.timestamp_ms,f.heartbeat_ms,f.timestamp_ms,self.scope.expires_ms,
                      connected=f.connected,cancel_uncertain=cv['unresolved'],snapshot_complete=f.snapshot_complete and linkage_valid,
                      position_ids=tuple(p['position_id'] for p in positions),pending_ids=(self.replay.intent['client_id'],) if pending else ())
        wd=self.watchdog.sample(health,now)
        if self.heads()!=f.source_heads:raise Blocked('source changed during watchdog observation')
        issues+=wd['issues'];s=self.store.get('state');s['halted']=s['halted'] or bool(issues) or wd['halted']
        result={'scope':'OFFLINE_UNIFIED_EVIDENCE','sequence':f.sequence,'source_heads':list(f.source_heads),'issues':sorted(set(issues)),
                'halted':s['halted'],'margin':budget,'fixture_flat_evidence':bool(flat_link and not issues and wd['two_sample_flat_evidence_in_fixture_model']),
                'fresh_evidence':True,'execution_authority':False,'broker_flat_verified':False,'native_worker_activated':False}
        with self.store.db:
            s.update(sequence=f.sequence,last_now=now,digest=fingerprint,result=result,pending=None)
            self.store.put('state',s);self.store.event('UNIFIED_EVIDENCE_COMPLETE',result)
        return result

    def close(self):self.store.close()

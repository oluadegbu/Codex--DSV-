"""Durable cancellation observations around the existing FillReplay; never sends cancel."""
import hashlib
from phase7.simulator import Ledger,Blocked,canonical
from operator_strategy.adapter_events import FIELDS
from phase6_2.readiness import nonnegative,decimal

class CancelReview:
    def __init__(self,path,replay,*,initialize=False):
        if replay.owner_digest is None:raise Blocked('original owner required')
        self.replay=replay
        self.store=Ledger(path,{'role':'OFFLINE_CANCEL_REVIEW','intent':replay.intent,'owner':replay.owner_digest},initialize)
        if self.store.was_new:
            with self.store.db:
                self.store.put('state',{'requested':False,'confirmed':False,'quarantined':False,'pending':None,'seen':{},'observed_fill':'0','reason':''})
        self.store.require(('state',))
        state=self.store.get('state')
        if state['pending'] is not None:self._quarantine('CRASH_DURING_EVENT_REPLAY')

    def _quarantine(self,reason,event=None):
        with self.store.db:
            s=self.store.get('state');s['quarantined']=True;s['reason']=reason;s['pending']=None
            if event is not None:s['observed_fill']=str(max(decimal(s['observed_fill']),nonnegative(event['cumulative_lots'])))
            self.store.put('state',s);self.store.event('CANCEL_QUARANTINE_LATCHED',{'reason':reason,'event':event})

    def request(self):
        with self.store.db:
            s=self.store.get('state')
            if s['quarantined']:raise Blocked('quarantined cancellation; no automatic retry')
            if not s['requested']:
                s['requested']=True;self.store.put('state',s)
                self.store.event('CANCEL_REVIEW_REQUESTED_NO_BROKER_DISPATCH',{})
        return self.view()

    def observe(self,event):
        s=self.store.get('state')
        if s['quarantined']:raise Blocked('quarantine persists until independently reviewed reconciliation')
        if type(event) is not dict or set(event)!=FIELDS:raise Blocked('event schema')
        for k,v in self.replay.intent.items():
            if type(event[k]) is not type(v) or event[k]!=v:raise Blocked('foreign event; no adoption')
        amount=nonnegative(event['cumulative_lots'])
        if amount>decimal(self.replay.intent['requested_lots']):self._quarantine('OVERFILL',event);raise Blocked('overfill')
        eid=event['event_id']
        if type(eid) is not str or not 1<=len(eid)<=64:raise Blocked('event id')
        digest=hashlib.sha256(canonical(event).encode()).hexdigest()
        if eid in s['seen']:
            if s['seen'][eid]!=digest:self._quarantine('CONFLICTING_EVENT_REPLAY',event);raise Blocked('event conflict')
            return self.view()
        if len(s['seen'])>=1000:raise Blocked('event budget')
        with self.store.db:
            s['pending']=digest;self.store.put('state',s)
            self.store.event('OBSERVATION_DURABLE_BEFORE_REPLAY',{'event_sha256':digest})
        try:view=self.replay.apply(event)
        except (ValueError,ArithmeticError):
            self._quarantine('LATE_OR_INCONSISTENT_EVENT',event);raise
        with self.store.db:
            s=self.store.get('state');s['pending']=None;s['seen'][eid]=digest
            s['observed_fill']=str(max(decimal(s['observed_fill']),amount))
            if event['status']=='CANCELLED':s['confirmed']=True
            if view['sequence_gap']:s['quarantined']=True;s['reason']='EVENT_SEQUENCE_GAP'
            self.store.put('state',s);self.store.event('CANCEL_OBSERVATION_RECONCILED',{'view':view})
        return self.view()

    def view(self):
        s=self.store.get('state');v=self.replay.store.get('view')
        unresolved=s['quarantined'] or s['pending'] is not None or v['reconciliation_required'] or (s['requested'] and not s['confirmed'] and v['status'] not in ('FILLED','REJECTED'))
        return {'scope':'OFFLINE_CANCEL_EVIDENCE','quarantined':s['quarantined'],'reason':s['reason'],
                'cancel_requested':s['requested'],'cancel_confirmed':s['confirmed'],'unresolved':bool(unresolved),
                'observed_fill_lots':str(max(decimal(s['observed_fill']),decimal(v['confirmed_filled_lots']))),'remaining_replay_lots':v['unresolved_lots'],
                'submission_retry_allowed':False,'execution_authority':False}

    def close(self):self.store.close()

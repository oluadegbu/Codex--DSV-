"""Compatible durable offline event replay using existing reducer and fixture Ledger.

Evidence simulation only: no broker send/cancel/modify and no partial-stop coverage
claim. An unresolved cancellation or gap is never turned into a new order.
"""
import hashlib
from phase7.simulator import Ledger, Blocked, canonical
from operator_strategy.adapter_events import reconcile_events


class FillReplay:
    def __init__(self,path,intent,*,initialize=False,owner_digest=None):
        reconcile_events(intent,())
        self.intent=dict(intent)
        binding={'role':'OFFLINE_PARTIAL_FILL_REPLAY','intent':intent}
        if owner_digest is not None:
            if type(owner_digest) is not str or len(owner_digest)!=64 or any(x not in '0123456789abcdef' for x in owner_digest):raise Blocked('explicit reviewed owner digest required')
            binding['owner_digest']=owner_digest
        self.owner_digest=owner_digest
        self.store=Ledger(path,binding,initialize)
        if self.store.was_new:
            with self.store.db:
                self.store.put('events',[])
                self.store.put('view',reconcile_events(intent,()))
        self.store.require(('events','view'))
        if self.store.get('view')!=reconcile_events(self.intent,tuple(self.store.get('events'))):
            self.store.close();raise Blocked('replay view/stream mismatch')

    def apply(self,event):
        with self.store.db:
            events=self.store.get('events')
            # Reducer handles identity/replay/gaps/terminal state. Bound retained events.
            if len(events)>=1000:raise Blocked('bounded event replay exhausted')
            if event in events:return self.store.get('view')
            candidate=events+[event]
            view=reconcile_events(self.intent,tuple(candidate))
            self.store.put('events',candidate);self.store.put('view',view)
            self.store.event('PARTIAL_FILL_EVIDENCE_RECONCILED',{'event_sha256':hashlib.sha256(canonical(event).encode()).hexdigest(),'view':view})
            return view

    def close(self):self.store.close()
